"""Null check of Guanghao's draft score_4curve.py: random features, random labels, n=30+30.
If the bootstrap is unbiased, the 95% lower bound of Delta_AUC exceeds 0 in about 5% of runs."""
import sys, json, numpy as np
sys.path.insert(0, ".")
import draft1_score_4curve as g
from sklearn.linear_model import LogisticRegression
rng = np.random.default_rng(7); np.random.seed(7)
R, B = int(sys.argv[1]), int(sys.argv[2])
res = []
for r in range(R):
    y = np.array([1]*30 + [0]*30); X4 = rng.normal(size=(60, 6)); Xh = X4[:, 3:4]
    m = LogisticRegression(solver="lbfgs", max_iter=1000)
    mean_d, lb = g.paired_bootstrap_delta(y, Xh, X4, B, m)
    res.append((mean_d, lb)); print(f"run {r+1}/{R} mean_delta={mean_d:.3f} lb={lb:.3f}", flush=True)
md = np.array(res)
out = {"runs": R, "boot": B, "mean_of_mean_delta": round(float(md[:,0].mean()), 3),
       "share_lb_gt_0": float((md[:,1] > 0).mean()), "share_lb_gt_0.05": float((md[:,1] > 0.05).mean())}
print(json.dumps(out)); json.dump(out, open("null_check_v1.result.json", "w"), indent=1)
