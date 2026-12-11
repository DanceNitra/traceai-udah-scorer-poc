"""Second, independent path for length_control_C.json: pandas features, sklearn roc_auc_score,
statsmodels-free residuals via numpy.polyfit, plus a length-matched pair check."""
import json, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
c = pd.read_csv("../confirm_run/C_prefix.csv").sort_values(["session.id", "turn_index"])
lab = pd.read_csv("../swe_extract/labels_confirm.csv").set_index("session.id")["label"]
def feats(g):
    D = g.D.values; n = len(g); d = np.diff(D)
    return pd.Series(dict(n=n, U=g.U.mean(), D=D.mean(), A=g.A.mean(), Hm=g.H.mean(),
        Az=(g.A.abs() <= 1e-9).mean(), Dch=(d[1:] * d[:-1] < 0).sum() / (n - 2)))
f = c.groupby("session.id").apply(feats); f = f[f.n >= 3]; y = lab.loc[f.index].values
CUR = ["U", "D", "A", "Hm", "Az", "Dch"]
def oof(cols, Xm=None):
    Xm = f[cols].values if Xm is None else Xm; s = np.zeros(len(y)); k = np.zeros(len(y))
    for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=20261208).split(Xm, y):
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(Xm[tr], y[tr])
        s[te] += m.predict_proba(Xm[te])[:, 1]; k[te] += 1
    return s / k
mine = json.load(open("length_control_C.json"))
r = dict(n=len(y), auc_length=roc_auc_score(y, oof(["n"])), auc_curves=roc_auc_score(y, oof(CUR)),
         auc_length_plus_curves=roc_auc_score(y, oof(["n"] + CUR)))
ln = np.log(f.n.values)
R = np.column_stack([f[cc].values - np.polyval(np.polyfit(ln, f[cc].values, 1), ln) for cc in CUR])
r["residualised"] = roc_auc_score(y, oof(None, R))
r["spearman"] = {cc: round(f[cc].corr(f.n, method="spearman"), 3) for cc in CUR}
for k in ["auc_length", "auc_curves", "auc_length_plus_curves"]:
    print(k, round(r[k], 4), "first path", mine["incremental"][k])
print("residualised", round(r["residualised"], 4), "first path", mine["residualised_curves_auc"])
print("spearman", r["spearman"] == mine["spearman_with_length"])
# Length-matched pairs: each Loop vs each Normal whose n differs by at most 10 %.
sc = oof(CUR); L = np.where(y == 1)[0]; N0 = np.where(y == 0)[0]; wins = pairs = 0; used_l = set()
nv = f.n.values
for i in L:
    for j in N0:
        if abs(nv[i] - nv[j]) <= 0.10 * max(nv[i], nv[j]):
            pairs += 1; used_l.add(i); wins += (sc[i] > sc[j]) + 0.5 * (sc[i] == sc[j])
print("matched pairs", pairs, "loops in a pair", len(used_l), "of", len(L),
      "curve AUC on matched pairs", round(wins / pairs, 4) if pairs else None)
json.dump(dict(second_path={k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()},
               matched_pairs=pairs, loops_in_a_pair=len(used_l),
               matched_pair_auc_curves=round(wins / pairs, 4) if pairs else None),
          open("check_length_control_C.json", "w"), indent=1, default=float)
# Two-way cluster bootstrap (resample Loop and Normal sessions separately) for the matched-pair AUC.
P = [(i, j) for i in L for j in N0 if abs(nv[i] - nv[j]) <= 0.10 * max(nv[i], nv[j])]
rng = np.random.default_rng(20261208); bs = []
wl = {i: 0 for i in L}; wn = {j: 0 for j in N0}
for _ in range(2000):
    cl = np.bincount(rng.choice(L, len(L)), minlength=len(y)); cn = np.bincount(rng.choice(N0, len(N0)), minlength=len(y))
    w = np.array([cl[i] * cn[j] for i, j in P], float)
    if w.sum() == 0: continue
    v = np.array([(sc[i] > sc[j]) + 0.5 * (sc[i] == sc[j]) for i, j in P])
    bs.append((w * v).sum() / w.sum())
lo = round(float(np.quantile(bs, 0.05)), 4)
print("matched-pair AUC one-sided 95% lower bound", lo, "boot", len(bs))
d = json.load(open("check_length_control_C.json")); d["matched_pair_auc_lb95_one_sided"] = lo
json.dump(d, open("check_length_control_C.json", "w"), indent=1)
# Split by length (post hoc): short (n < 77) and long (n >= 77) matched pairs, same cluster bootstrap.
for name, keep in [("short_n_lt_77", lambda i: nv[i] < 77), ("long_n_ge_77", lambda i: nv[i] >= 77)]:
    Q = [(i, j) for i, j in P if keep(i)]; v = np.array([(sc[i] > sc[j]) + 0.5 * (sc[i] == sc[j]) for i, j in Q]); bs = []
    for _ in range(2000):
        cl = np.bincount(rng.choice(L, len(L)), minlength=len(y)); cn = np.bincount(rng.choice(N0, len(N0)), minlength=len(y))
        w = np.array([cl[i] * cn[j] for i, j in Q], float)
        if w.sum(): bs.append((w * v).sum() / w.sum())
    d[name] = dict(pairs=len(Q), loops=len({i for i, _ in Q}), normals=len({j for _, j in Q}),
                   auc_curves=round(float(v.mean()), 4), lb95_one_sided=round(float(np.quantile(bs, 0.05)), 4),
                   ub95_one_sided=round(float(np.quantile(bs, 0.95)), 4))
    print(name, d[name])
json.dump(d, open("check_length_control_C.json", "w"), indent=1)
