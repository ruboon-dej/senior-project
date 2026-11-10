"""Continuous-signing (sentence) evaluation of ThSL -> Thai recognition on TSL-51.

TSL-51 (Viriyaroj, 2026; CC BY-NC-SA 4.0; see docs/thsl-datasets.md) has 252
webcam videos of 76 sentences (3-6 signs each) by a signer not in e-TSL:
228 signed without pauses ("no_space") and 24 with pauses ("with_space").

Expected local data (gitignored): datasets/tsl51/metadata/sentence_metadata.csv
and datasets/tsl51/videos/user_sentence/*.mp4. MediaPipe landmarks are cached
in datasets/tsl51/poses_sentence/ on the first run.

    python eval_tsl51_sentences.py            # dev + test summary
    python eval_tsl51_sentences.py --show 20  # also print 20 test predictions

Split: sentences (not videos) are split, so every video of a sentence is in
the same split. dev (every 4th sentence id, sorted) is for tuning; report test.

Metric: word error rate (WER) = (substitutions + deletions + insertions) /
number of signs in the label. Words not in the e-TSL dictionary (6 of the 50
TSL-51 words) can never be recognized and count as errors; "WER in-vocab" is
measured on sentences whose words are all in e-TSL.
"""

import argparse
import csv
import os
from collections import defaultdict
from multiprocessing import Pool

import thsl2thai as t
from eval_thsl_clips import edit_distance

SRC = os.path.join(t.BACKEND_DIR, "datasets", "tsl51")
POSES = os.path.join(SRC, "poses_sentence")


def load_rows():
    with open(os.path.join(SRC, "metadata", "sentence_metadata.csv"), encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if r["extraction_status"] == "ok"]
    ids = sorted({r["sentence_id"] for r in rows})
    dev = set(ids[::4])
    for r in rows:
        r["split"] = "dev" if r["sentence_id"] in dev else "test"
        r["words"] = r["sentence_clean"].split()
    return rows


def load_pose(row):
    """MediaPipe landmarks of one video, extracted once and cached."""
    from pose_format import Pose

    dst = os.path.join(POSES, row["video_id"] + ".pose")
    if not os.path.exists(dst):
        frames, fps = t._read_frames(os.path.join(SRC, row["video_path"]))
        pose = t.extract_pose(frames, fps)
        with open(dst + ".tmp", "wb") as fh:
            pose.write(fh)
        os.replace(dst + ".tmp", dst)
    with open(dst, "rb") as fh:
        return Pose.read(fh.read())


def _extract(row):
    load_pose(row)
    return row["video_id"]


def recognize(row):
    pose = load_pose(row)
    feats, wrist_y, _ = t._frame_features(pose.body.data[:, 0], pose.body.confidence[:, 0])
    if len(feats) < 2:
        return []
    return [s.candidates[0].text for s in t.recognize_features(feats, wrist_y, float(pose.body.fps))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", type=int, default=0, help="print N test predictions")
    args = ap.parse_args()

    rows = load_rows()
    os.makedirs(POSES, exist_ok=True)
    with Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        pool.map(_extract, rows)

    vocab = {i.thai for i in t.sign_info().values()}
    stats = defaultdict(lambda: [0, 0])  # key -> [errors, words]
    count_ok = defaultdict(lambda: [0, 0])
    shown = 0
    for r in rows:
        pred = recognize(r)
        err = edit_distance(r["words"], pred)
        in_vocab = all(w in vocab for w in r["words"])
        for key in (r["split"], f"{r['split']}/{r['recording_variation']}",
                    *( [f"{r['split']}/in-vocab"] if in_vocab else [])):
            stats[key][0] += err
            stats[key][1] += len(r["words"])
            count_ok[key][0] += len(pred) == len(r["words"])
            count_ok[key][1] += 1
        if r["split"] == "test" and shown < args.show:
            shown += 1
            print(f"{' '.join(r['words'])}  ->  {' '.join(pred)}")

    if args.show:
        print()
    print(f"{'subset':24} {'videos':>6} {'WER':>7} {'sign count ok':>14}")
    for key in sorted(stats):
        e, n = stats[key]
        ok, v = count_ok[key]
        print(f"{key:24} {v:6d} {e / n:7.1%} {ok / v:14.1%}")


if __name__ == "__main__":
    main()
