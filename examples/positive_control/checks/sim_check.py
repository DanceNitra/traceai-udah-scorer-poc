"""Null, length and power checks of score_4curve.evaluate on synthetic sessions.
Usage: python sim_check.py RUNS BOOTSTRAP N_PER_GROUP null,length,signal
null: features carry no label information. length: loops are only longer (the confound).
signal: loops have A stuck at zero and fewer D direction changes, H uninformative."""
import sys, json, numpy as np, pandas as pd
import sys; sys.path.insert(0, ".."); import score_4curve as v
v.FROZEN["bootstrap_iterations"] = int(sys.argv[2])
R = int(sys.argv[1]); N = int(sys.argv[3]); out = {}
def session(rng, loop, mode):
    n = int(rng.integers(3, 9)) + (int(rng.integers(3, 8)) if loop and mode in ("length", "signal") else 0)
    U, D, H = rng.uniform(0.6, 1, n), rng.uniform(0.6, 1, n), rng.uniform(0.3, 0.8, n)
    A = np.where(rng.random(n) < 0.5, 0.0, rng.uniform(0, 0.6, n))
    if loop and mode == "signal":
        A = np.where(rng.random(n) < 0.85, 0.0, A); D = np.sort(D)[::-1]
    return pd.DataFrame({"U": U, "D": D, "A": A, "H": H})
for mode in sys.argv[4].split(","):
    wins = 0
    for r in range(R):
        rng = np.random.default_rng(1000 * r + len(mode))
        rows = [{"label": lab, **v.features(session(rng, lab, mode))} for lab in [1]*N + [0]*N]
        res = v.evaluate(pd.DataFrame(rows), rng_seed=r); wins += res["success"]
        print(f"{mode} {r+1}/{R} {res}", flush=True)
    out[mode] = {"runs": R, "success_rate": wins / R}
print(json.dumps(out)); json.dump(out, open("sim_v2_n%d.result.json" % N, "w"), indent=1)
