"""Descriptive run on the heat-death set: frozen features and frozen evaluate(), below the prereg minimum of 50 per group.
Nothing here is a prereg verdict. Usage: python describe.py SCORE_4CURVE TURN_SCORES LABELS OUT_JSON"""
import sys, json, importlib.util
import numpy as np
from sklearn.metrics import roc_auc_score
spec = importlib.util.spec_from_file_location("s4", sys.argv[1]); s4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s4)
df, excl = s4.build(sys.argv[2], sys.argv[3])
cols = [c for c in df.columns if c not in ("session.id", "label")]
out = {"excluded": excl, "n": df["label"].value_counts().to_dict(), "group_means": {}, "single_feature_auc": {}}
for c in cols:
    out["group_means"][c] = {"heat(1)": round(float(df[df.label == 1][c].mean()), 4), "norm(0)": round(float(df[df.label == 0][c].mean()), 4)}
    out["single_feature_auc"][c] = round(float(roc_auc_score(df.label, df[c])), 3)
try:
    ev = s4.evaluate(df)
    out["frozen_evaluate_below_minimum"] = ev
except Exception as e:
    out["frozen_evaluate_below_minimum"] = f"not run: {type(e).__name__}: {e}"
json.dump(out, open(sys.argv[4], "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
