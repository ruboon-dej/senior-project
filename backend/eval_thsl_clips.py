"""Measure ThSL -> Thai recognition accuracy on saved camera test clips.

Clips are saved from the ThSL -> Thai page ("Save as test clip") into
test_clips/: <id>.<webm|mp4|mov> + <id>.json with the words actually signed.

    python eval_thsl_clips.py              # summary + per-clip table
    python eval_thsl_clips.py --csv out.csv

A label word matches a candidate if it equals the candidate's Thai word
(any sense), or its exact gloss when the label names a sense, e.g. 'ตา(2)'.

Metrics:
  sign count  - clips where the number of detected signs equals the label
  exact       - clips whose top-1 words equal the label exactly
  top-1/top-5 - per sign, over clips with the right sign count
  WER         - word error rate of the top-1 sequence vs the label
"""

import argparse
import csv
import glob
import json
import os

from thsl2thai import TEST_CLIPS_DIR, VideoError, recognize_video


def matches(label_word, candidate):
    if "(" in label_word or "_sign" in label_word:
        return candidate.gloss == label_word
    return candidate.text == label_word


def edit_distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=TEST_CLIPS_DIR)
    ap.add_argument("--csv", help="write per-clip results to this CSV file")
    args = ap.parse_args()

    clips = sorted(glob.glob(os.path.join(args.dir, "*.json")))
    if not clips:
        print(f"No test clips in {args.dir}")
        return

    rows = []
    n_count = n_exact = n_signs = top1 = top5 = 0
    errors = words_total = 0
    for meta_path in clips:
        with open(meta_path, encoding="utf8") as fh:
            meta = json.load(fh)
        label = meta["words"]
        try:
            segments, _ = recognize_video(os.path.join(args.dir, meta["video"]))
        except VideoError as err:
            segments = []
            print(f"{meta['video']}: {err}")
        predicted = [s.candidates[0] for s in segments]
        pred_words = [c.gloss if "(" in w else c.text for c, w in zip(predicted, label)]
        pred_words += [c.text for c in predicted[len(label):]]

        count_ok = len(segments) == len(label)
        exact = count_ok and all(matches(w, c) for w, c in zip(label, predicted))
        n_count += count_ok
        n_exact += exact
        if count_ok:
            for w, seg in zip(label, segments):
                n_signs += 1
                top1 += matches(w, seg.candidates[0])
                top5 += any(matches(w, c) for c in seg.candidates)
        errors += edit_distance(label, pred_words)
        words_total += len(label)
        rows.append({
            "clip": meta["video"],
            "label": " ".join(label),
            "predicted": " ".join(pred_words),
            "sign_count_ok": count_ok,
            "exact": exact,
            "top5_per_sign": " | ".join(" ".join(c.text for c in s.candidates) for s in segments),
        })

    n = len(clips)
    print(f"clips: {n}")
    print(f"sign count correct: {n_count}/{n} = {n_count / n:.1%}")
    print(f"exact sequence:     {n_exact}/{n} = {n_exact / n:.1%}")
    if n_signs:
        print(f"per-sign top-1:     {top1}/{n_signs} = {top1 / n_signs:.1%}")
        print(f"per-sign top-5:     {top5}/{n_signs} = {top5 / n_signs:.1%}")
    print(f"WER (top-1):        {errors / max(words_total, 1):.1%}")
    print()
    for r in rows:
        mark = "OK " if r["exact"] else "ERR"
        print(f"{mark} {r['clip']}: '{r['label']}' -> '{r['predicted']}'  [{r['top5_per_sign']}]")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nwrote {args.csv}")


if __name__ == "__main__":
    main()
