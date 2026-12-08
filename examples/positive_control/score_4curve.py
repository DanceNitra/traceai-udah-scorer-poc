"""
score_4curve.py: pre-registered comparison of U/D/A/H curve features vs. H alone.

Input: a udah-scorer per-turn CSV (`udah traceai <file> --out csv`, columns session.id,
turn_index, U, D, A, H) and a labels CSV (session.id,label; 1 = loop, 0 = normal).
Labels are assigned from the issue text before any trace is scored.

Changes from draft 1:
- Features are extracted here from the per-turn scores, so the feature definitions are frozen too.
- One set of out-of-fold scores per model (repeated stratified k-fold, fixed seed, identical folds
  for every model). The bootstrap resamples sessions over these fixed out-of-fold scores, so no
  bootstrap AUC is ever computed on data the model was fitted on.
- Two controls the 4-curve model must beat: the frozen H rule's own inputs (H_last, H_drop, H_mean)
  and trace length alone (n_turns). Loops are longer by definition, so a count feature can win
  on length alone; D_dir_changes is therefore a rate per possible change.
- Fixed seeds; every exclusion is counted and reported.
"""
import json, sys, hashlib
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FROZEN = {
    "seed": 20261208,
    "cv": "RepeatedStratifiedKFold(n_splits=5, n_repeats=20)",
    "combiner": "StandardScaler + LogisticRegression(lbfgs, C=1.0, max_iter=1000)",
    "bootstrap_iterations": 10000,
    "one_sided_level": 0.95,
    "min_per_group": 50,
    "min_scored_turns": 3,
    "a_zero_eps": 1e-9,
    "improvement_margin": 0.05,
    "decision": "SUCCESS iff the one-sided 95% lower bound of AUC(4curve)-AUC(H) > 0 AND of "
                "AUC(4curve)-AUC(length) > 0 AND the point estimate of AUC(4curve)-AUC(H) >= margin",
    "features": {
        "4curve": ["U_mean", "D_mean", "A_mean", "H_mean", "A_zero_ratio", "D_dir_change_rate"],
        "H": ["H_last", "H_drop", "H_mean"],
        "length": ["n_turns"],
    },
}

def features(turns):
    """turns: DataFrame of one session, sorted by turn_index."""
    U, D, A, H = (turns[c].to_numpy(float) for c in "UDAH")
    n = len(H)
    changes = sum(1 for i in range(2, n) if (D[i] - D[i-1]) * (D[i-1] - D[i-2]) < 0)
    return {"n_turns": n, "U_mean": U.mean(), "D_mean": D.mean(), "A_mean": A.mean(), "H_mean": H.mean(),
            "A_zero_ratio": float((np.abs(A) <= FROZEN["a_zero_eps"]).mean()),
            "D_dir_change_rate": changes / (n - 2) if n > 2 else 0.0,
            "H_last": H[-1], "H_drop": float(H.max() - H[-1])}

def build(scores_csv, labels_csv):
    s = pd.read_csv(scores_csv, encoding="utf-8-sig")
    lab = pd.read_csv(labels_csv, encoding="utf-8-sig")
    excluded = {"no_label": 0, "nan_score": 0, "too_few_turns": 0}
    rows = []
    labels = dict(zip(lab["session.id"], lab["label"]))
    for sid, t in s.groupby("session.id"):
        if sid not in labels: excluded["no_label"] += 1; continue
        t = t.sort_values("turn_index")
        if t[list("UDAH")].isna().any().any(): excluded["nan_score"] += 1; continue
        if len(t) < FROZEN["min_scored_turns"]: excluded["too_few_turns"] += 1; continue
        rows.append({"session.id": sid, "label": int(labels[sid]), **features(t)})
    missing = sorted(set(labels) - set(s["session.id"]))
    excluded["labelled_but_not_scored"] = len(missing)
    return pd.DataFrame(rows), excluded

def oof_scores(X, y, folds):
    """Mean out-of-fold probability per session over all repeats; identical folds for every model."""
    tot, cnt = np.zeros(len(y)), np.zeros(len(y))
    for tr, te in folds:
        m = make_pipeline(StandardScaler(), LogisticRegression(solver="lbfgs", C=1.0, max_iter=1000))
        m.fit(X[tr], y[tr]); tot[te] += m.predict_proba(X[te])[:, 1]; cnt[te] += 1
    return tot / cnt

def boot_lower(y, a, b, rng):
    """One-sided lower bound of AUC(a)-AUC(b), resampling sessions within each class."""
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    d = np.empty(FROZEN["bootstrap_iterations"])
    for k in range(len(d)):
        i = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        d[k] = roc_auc_score(y[i], a[i]) - roc_auc_score(y[i], b[i])
    return float(np.percentile(d, (1 - FROZEN["one_sided_level"]) * 100))

def evaluate(df, rng_seed=None):
    seed = FROZEN["seed"] if rng_seed is None else rng_seed
    y = df["label"].to_numpy(int)
    folds = list(RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=seed).split(np.zeros(len(y)), y))
    sc = {k: oof_scores(df[v].to_numpy(float), y, folds) for k, v in FROZEN["features"].items()}
    auc = {k: roc_auc_score(y, v) for k, v in sc.items()}
    rng = np.random.default_rng(seed)
    lb_h, lb_len = boot_lower(y, sc["4curve"], sc["H"], rng), boot_lower(y, sc["4curve"], sc["length"], rng)
    d = auc["4curve"] - auc["H"]
    ok = lb_h > 0 and lb_len > 0 and d >= FROZEN["improvement_margin"]
    return {"auc": {k: round(v, 4) for k, v in auc.items()}, "delta_vs_H": round(d, 4),
            "lb95_vs_H": round(lb_h, 4), "lb95_vs_length": round(lb_len, 4), "success": bool(ok)}

if __name__ == "__main__":
    df, excl = build(sys.argv[1], sys.argv[2])
    n1, n0 = int((df.label == 1).sum()), int((df.label == 0).sum())
    rep = {"n_loop": n1, "n_normal": n0, "excluded": excl,
           "config_sha256": hashlib.sha256(json.dumps(FROZEN, sort_keys=True).encode()).hexdigest()}
    if min(n1, n0) < FROZEN["min_per_group"]:
        rep["verdict"] = "INCONCLUSIVE: fewer than %d sessions in a group" % FROZEN["min_per_group"]
    else:
        r = evaluate(df); rep.update(r); rep["verdict"] = "SUCCESS" if r["success"] else "NOT SHOWN"
    print(json.dumps(rep, indent=1))
    json.dump(rep, open("4curve_validation_report.json", "w"), indent=1)
