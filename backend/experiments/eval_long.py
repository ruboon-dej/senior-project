import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.getcwd())
os.environ["GLOSS_BACKEND"] = "mt5"

import pandas as pd

from data_split import gloss_clean, load_split, thai_raw
from gloss_backends import get_glosses, translate_one

N = 200
JOINERS = {"single": None, "space": " ", "and": "และ", "none": ""}


def norm(glosses):
    return [g.translate(str.maketrans("", "", "()./")) for g in glosses]


def edit_distance(ref, hyp):
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i]
        for j, h in enumerate(hyp, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1]


def score(ref, hyp):
    ref, hyp = norm(ref), norm(hyp)
    common = sum((Counter(ref) & Counter(hyp)).values())
    return {
        "exact": int(ref == hyp),
        "wer": edit_distance(ref, hyp) / max(len(ref), 1),
        "recall": common / max(len(ref), 1),
    }


def main():
    _, _, test = load_split("datasets/deepcut_dedup.csv")
    pairs = [(thai_raw(t), gloss_clean(g).split()) for t, g in test]
    random.Random(0).shuffle(pairs)
    rows = []
    for i in range(N):
        first, second = pairs[2 * i], pairs[2 * i + 1]
        for name, joiner in JOINERS.items():
            if joiner is None:
                text, ref = first
            else:
                text, ref = first[0] + joiner + second[0], first[1] + second[1]
            for mode, translate in (("model", translate_one), ("system", get_glosses)):
                hyp = list(translate(text))
                rows.append({"case": name, "mode": mode, "thai": text,
                             "reference": " ".join(ref), "prediction": " ".join(hyp),
                             **score(ref, hyp)})
        if (i + 1) % 20 == 0:
            print(f"{i + 1}/{N}", flush=True)
    result = pd.DataFrame(rows)
    os.makedirs("experiments/results/long", exist_ok=True)
    result.to_csv("experiments/results/long/mt5_long.csv", index=False, encoding="utf-8-sig")
    summary = result.groupby(["case", "mode"], sort=False)[["exact", "wer", "recall"]].mean() * 100
    print(summary.round(2).to_string())


if __name__ == "__main__":
    main()
