"""EXPLORATORY, post-unblinding length control for analysis C.
Not part of the pre-registration. It does not change the frozen NOT SHOWN verdict.
Question: do the four curves carry Loop signal beyond trace length?
Inputs: ../confirm_run/C_prefix.csv and ../swe_extract/labels_confirm.csv.
n = number of scored prefix points (one per 500 characters), the frozen length feature."""
import csv, json, time, numpy as np
from collections import defaultdict
from scipy.stats import spearmanr
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

SEED = 20261208
def mw_auc(y, s):
    y = np.asarray(y); s = np.asarray(s, float)
    order = s.argsort(kind="mergesort"); r = np.empty(len(s)); ss = s[order]; i = 0
    while i < len(ss):
        j = i
        while j + 1 < len(ss) and ss[j + 1] == ss[i]: j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    n1 = (y == 1).sum(); n0 = (y == 0).sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

lab = {r["session.id"]: int(r["label"]) for r in csv.DictReader(open("../swe_extract/labels_confirm.csv", encoding="utf-8-sig"))}
ses = defaultdict(list)
for r in csv.DictReader(open("../confirm_run/C_prefix.csv", encoding="utf-8-sig")):
    ses[r["session.id"]].append((int(r["turn_index"]), *(float(r[c]) for c in "UDAH")))
F, y = [], []
for sid in sorted(ses):
    t = sorted(ses[sid]); n = len(t)
    if n < 3: continue
    U = [x[1] for x in t]; D = [x[2] for x in t]; A = [x[3] for x in t]; H = [x[4] for x in t]
    ch = sum(1 for i in range(2, n) if (D[i]-D[i-1])*(D[i-1]-D[i-2]) < 0)
    F.append(dict(n=n, logn=np.log(n), U=np.mean(U), D=np.mean(D), A=np.mean(A), Hm=np.mean(H),
                  Az=sum(1 for a in A if abs(a) <= 1e-9)/n, Dch=ch/(n-2)))
    y.append(lab[sid])
y = np.array(y); N = len(y)
CURVE = ["U", "D", "A", "Hm", "Az", "Dch"]
def X(cols, rows=None):
    M = np.array([[f[c] for c in cols] for f in F]); return M
def oof(M, yy):
    s = np.zeros(len(yy)); k = np.zeros(len(yy))
    for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=SEED).split(M, yy):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000)).fit(M[tr], yy[tr])
        s[te] += m.predict_proba(M[te])[:, 1]; k[te] += 1
    return s / k

t0 = time.time(); out = {"n_sessions": N, "n_loop": int(y.sum()), "exploratory": True}
nn = np.array([f["n"] for f in F])
# 1. How strongly each curve feature tracks length (Spearman with n).
out["spearman_with_length"] = {c: round(float(spearmanr([f[c] for f in F], nn)[0]), 3) for c in CURVE}
print("1/5 spearman", out["spearman_with_length"], flush=True)
# 2. Incremental value: length alone vs length + curves, same folds, same seed.
s_len = oof(X(["n"]), y); s_both = oof(X(["n"] + CURVE), y); s_cur = oof(X(CURVE), y)
a_len, a_both, a_cur = mw_auc(y, s_len), mw_auc(y, s_both), mw_auc(y, s_cur)
rng = np.random.default_rng(SEED); d = []
for _ in range(10000):
    i = rng.integers(0, N, N)
    if y[i].min() == y[i].max(): continue
    d.append(mw_auc(y[i], s_both[i]) - mw_auc(y[i], s_len[i]))
d = np.array(d)
out["incremental"] = dict(auc_length=round(a_len, 4), auc_curves=round(a_cur, 4), auc_length_plus_curves=round(a_both, 4),
    delta=round(a_both - a_len, 4), delta_lb95_one_sided=round(float(np.quantile(d, 0.05)), 4),
    delta_ub95_one_sided=round(float(np.quantile(d, 0.95)), 4), bootstrap_n=len(d))
print("2/5 incremental", out["incremental"], f"{time.time()-t0:.0f}s", flush=True)
# 3. Curves with length regressed out (each feature residualised on log n, whole sample).
L = np.column_stack([np.ones(N), [f["logn"] for f in F]])
R = np.column_stack([np.array([f[c] for f in F]) - L @ np.linalg.lstsq(L, np.array([f[c] for f in F]), rcond=None)[0] for c in CURVE])
out["residualised_curves_auc"] = round(mw_auc(y, oof(R, y)), 4)
print("3/5 residualised", out["residualised_curves_auc"], flush=True)
# 4. Length strata: quintiles of n; AUC of curve-only OOF score within each stratum, and pooled within-stratum AUC.
q = np.quantile(nn, [0.2, 0.4, 0.6, 0.8]); st = np.searchsorted(q, nn, side="right")
strata = []; num = den = 0.0
for g in range(5):
    m = st == g; yl = y[m]; n1 = int(yl.sum()); n0 = int((yl == 0).sum())
    row = dict(stratum=g, n_min=int(nn[m].min()), n_max=int(nn[m].max()), loop=n1, normal=n0)
    if n1 and n0:
        a = mw_auc(yl, s_cur[m]); row.update(auc_curves=round(a, 4), auc_length_within=round(mw_auc(yl, nn[m]), 4))
        num += a * n1 * n0; den += n1 * n0
    strata.append(row)
out["length_strata"] = strata; out["pooled_within_stratum_auc_curves"] = round(num / den, 4) if den else None
print("4/5 strata", strata, out["pooled_within_stratum_auc_curves"], flush=True)
# 5. Shuffle control on the incremental test.
ysh = np.random.default_rng(1).permutation(y)
out["shuffle_control"] = dict(auc_length_plus_curves=round(mw_auc(ysh, oof(X(["n"] + CURVE), ysh)), 4),
                              auc_length=round(mw_auc(ysh, oof(X(["n"]), ysh)), 4))
print("5/5 shuffle", out["shuffle_control"], f"{time.time()-t0:.0f}s", flush=True)
json.dump(out, open("length_control_C.json", "w"), indent=1)
