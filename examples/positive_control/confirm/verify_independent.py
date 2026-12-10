"""Independent recompute of the three confirmatory reports. Does not import score_4curve.py.
Features re-derived by hand, AUC by an own Mann-Whitney rank formula, CV re-implemented with a
different combiner path (sklearn Pipeline) on the same frozen seed. Plus a label-shuffle control."""
import csv, sys, json, numpy as np
from collections import defaultdict
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

def mw_auc(y, s):
    y = np.asarray(y); s = np.asarray(s, float)
    order = s.argsort(kind="mergesort"); r = np.empty(len(s)); 
    ss = s[order]; i = 0
    while i < len(ss):
        j = i
        while j + 1 < len(ss) and ss[j + 1] == ss[i]: j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    n1 = (y == 1).sum(); n0 = (y == 0).sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

def load(scores, labels):
    lab = {r["session.id"]: int(r["label"]) for r in csv.DictReader(open(labels, encoding="utf-8-sig"))}
    ses = defaultdict(list)
    for r in csv.DictReader(open(scores, encoding="utf-8-sig")):
        ses[r["session.id"]].append((int(r["turn_index"]), *(float(r[c]) for c in "UDAH")))
    F, y, short = [], [], 0
    for sid in sorted(ses):
        t = sorted(ses[sid]); n = len(t)
        if n < 3: short += 1; continue
        U = [x[1] for x in t]; D = [x[2] for x in t]; A = [x[3] for x in t]; H = [x[4] for x in t]
        ch = sum(1 for i in range(2, n) if (D[i]-D[i-1])*(D[i-1]-D[i-2]) < 0)
        f = dict(n=n, U=sum(U)/n, D=sum(D)/n, A=sum(A)/n, Hm=sum(H)/n,
                 Az=sum(1 for a in A if abs(a) <= 1e-9)/n, Dch=ch/(n-2), Hl=H[-1], Hd=max(H)-H[-1])
        F.append(f); y.append(lab[sid])
    return F, np.array(y), short

SETS = {"4curve": ["U","D","A","Hm","Az","Dch"], "H": ["Hl","Hd","Hm"], "length": ["n"]}
def cv_auc(F, y, cols, seed=20261208):
    X = np.array([[f[c] for c in cols] for f in F]); s = np.zeros(len(y)); k = np.zeros(len(y))
    for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=seed).split(X, y):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000)).fit(X[tr], y[tr])
        s[te] += m.predict_proba(X[te])[:, 1]; k[te] += 1
    return mw_auc(y, s / k)

out = {}
for name, sc in [("A", "A_turn_scores.csv"), ("B", "B_all_spans.csv"), ("C", "C_prefix.csv")]:
    F, y, short = load(sc, "../swe_extract/labels_confirm.csv")
    rep = json.load(open(name + "_out/4curve_validation_report.json"))
    mine = {k: round(cv_auc(F, y, v), 4) for k, v in SETS.items()}
    raw_len = round(mw_auc(y, [f["n"] for f in F]), 4)
    rng = np.random.default_rng(1); ysh = rng.permutation(y)
    shuf = round(cv_auc(F, ysh, SETS["4curve"]), 4)
    out[name] = dict(n_loop=int(y.sum()), n_normal=int((y == 0).sum()), short=short, mine=mine,
                     theirs=rep["auc"], max_abs_diff=max(abs(mine[k] - rep["auc"][k]) for k in mine),
                     raw_length_auc=raw_len, shuffled_label_4curve_auc=shuf)
    print(name, out[name], flush=True)
json.dump(out, open("verify_independent.json", "w"), indent=1)
