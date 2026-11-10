"""Cross-signer evaluation of ThSL -> Thai recognition on TSL-51.

TSL-51 (Viriyaroj, 2026; CC BY-NC-SA 4.0; see docs/thsl-datasets.md) has
webcam-style videos of a signer who is not in the e-TSL dictionary. Only the
words that also exist in e-TSL are scored (44 of its 50 distinct words), and
all 2,058 dictionary signs stay possible answers.

Expected local data (gitignored): datasets/tsl51/metadata/user_sign_metadata.csv
and datasets/tsl51/videos/user_sign/*.mp4 (download from Hugging Face).
MediaPipe landmarks are cached in datasets/tsl51/poses/ on the first run.

    python eval_tsl51.py

Reports, on the dataset's own "test" split:
  1. dictionary only                       (one e-TSL example per sign)
  2. + 1 personal example per word         (taught from the "calib" split)
  3. untaught words while half the words are taught (does teaching hurt them?)

Caveat: TSL-51 sometimes uses a different variant of a sign than e-TSL
(e.g. สวัสดี, ขอบคุณ), which no method can recognize from e-TSL alone.
"""

import csv
import os
import random
from collections import defaultdict
from multiprocessing import Pool

import numpy as np

import thsl2thai as t

SRC = os.path.join(t.BACKEND_DIR, "datasets", "tsl51")
POSES = os.path.join(SRC, "poses")


def _extract(row):
    from pose_format import Pose

    dst = os.path.join(POSES, row["video_id"] + ".pose")
    if not os.path.exists(dst):
        frames, fps = t._read_frames(os.path.join(SRC, row["video_path"]))
        pose = t.extract_pose(frames, fps)
        with open(dst, "wb") as fh:
            pose.write(fh)
    with open(dst, "rb") as fh:
        pose = Pose.read(fh.read())
    feats, wrist_y, _ = t._frame_features(pose.body.data[:, 0], pose.body.confidence[:, 0])
    if len(feats) < 2:
        return None
    runs = t._active_runs(wrist_y, float(pose.body.fps))
    start, end = (runs[0][0], runs[-1][1]) if runs else (0, len(feats))
    return t._resample(feats[start:end])


def predict(query, templates, labels):
    dist = np.minimum(t.dtw_distances(query, templates), t.dtw_distances(t._mirror(query), templates))
    ranked = []
    for i in np.argsort(dist):
        if labels[i] not in ranked:
            ranked.append(labels[i])
            if len(ranked) == 5:
                break
    return ranked


def main():
    glosses, dictionary = t._dictionary_templates()
    info = t.sign_info()
    texts = [info[g].thai for g in glosses]
    rows = [
        r for r in csv.DictReader(open(os.path.join(SRC, "metadata", "user_sign_metadata.csv"), encoding="utf-8-sig"))
        if r["sign_clean"] in set(texts)
    ]
    os.makedirs(POSES, exist_ok=True)
    with Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        seqs = pool.map(_extract, rows)

    calib, test = defaultdict(list), []
    for row, seq in zip(rows, seqs):
        if seq is None:
            continue
        if row["subset"] == "calib":
            calib[row["sign_clean"]].append(seq)
        else:
            test.append((row["sign_clean"], seq))
    print(f"TSL-51: {len(calib)} words shared with e-TSL, {len(test)} test clips, "
          f"{len(glosses)} dictionary signs\n")

    def score(templates, labels, items):
        top1 = top5 = 0
        for label, seq in items:
            ranked = predict(seq, templates, labels)
            top1 += ranked[0] == label
            top5 += label in ranked
        return top1 / len(items), top5 / len(items)

    t1, t5 = score(dictionary, texts, test)
    print(f"1. dictionary only:                 top-1 {t1:.1%}  top-5 {t5:.1%}")

    taught = [(w, qs[0]) for w, qs in calib.items()]
    templates = np.concatenate([dictionary, np.stack([q for _, q in taught])])
    t1, t5 = score(templates, texts + [w for w, _ in taught], test)
    print(f"2. + 1 personal example per word:   top-1 {t1:.1%}  top-5 {t5:.1%}")

    base, with_half, stolen = [], [], []
    words = sorted(calib)
    for rep in range(4):
        random.Random(rep).shuffle(words)
        half = set(words[: len(words) // 2])
        templates = np.concatenate([dictionary, np.stack([calib[w][0] for w in half])])
        labels = texts + list(half)
        for label, seq in test:
            if label in half:
                continue
            base.append(predict(seq, dictionary, texts)[0] == label)
            pred = predict(seq, templates, labels)[0]
            with_half.append(pred == label)
            stolen.append(pred in half)
    print(f"3. untaught words: top-1 {np.mean(base):.1%} without teaching, "
          f"{np.mean(with_half):.1%} with the other half taught "
          f"({np.mean(stolen):.1%} wrongly predicted as a taught word)")


if __name__ == "__main__":
    main()
