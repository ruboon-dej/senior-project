import sys
sys.path.insert(0, ".")
import pandas as pd
import gloss_backends
from run_comparison import norm, edit_distance
from data_split import gloss_clean

gloss_backends.BACKEND = name = sys.argv[1]
d = pd.read_csv("experiments/eval_real.csv", encoding="utf-8-sig")
rows = []
for r in d.itertuples():
    ref = [norm(g) for g in gloss_clean(r.ThSL).split()]
    hyp = list(gloss_backends.get_glosses(r.Thai_raw))
    h = [norm(g) for g in hyp]
    rows.append({"thai": r.Thai_raw, "reference": r.ThSL, "prediction": " ".join(hyp),
                 "exact": int(ref == h), "wer": edit_distance(ref, h) / len(ref)})
out = pd.DataFrame(rows)
out.to_csv(f"experiments/results/real/{name}_real.csv", index=False, encoding="utf-8-sig")
print(name, "exact", out.exact.mean(), "wer", out.wer.mean())
