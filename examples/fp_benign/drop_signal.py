"""Within-conversation signal: does H DROP from one assistant turn to the next?

Benign side: the per-turn H of every oasst1 conversation with 2+ assistant turns, read from
fp_benign.result.json (written by fp_benign.py, same udah-scorer 0.1.0 wheel).
V2 side: the ten bad cases and their ten controls, run again through `udah cases`.
In V2, turn 1 is the same in both files; turn 2 is the bad reply or the sound control.

Signal: drop = H(previous turn) - H(this turn). A conversation is flagged when a drop exceeds d.
  benign FP "any"  : any consecutive drop > d
  benign FP "last" : the drop into the last turn > d
  V2: drop into turn 2, bad vs control.
Calibration: d at which benign "any" FP is about 1 % and 5 % (en, all), then what V2 still catches.

Usage: python drop_signal.py <udah python> <poc repo root>
"""
import csv
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY, POC = sys.argv[1], sys.argv[2]


def run_udah(path):
    d = tempfile.mkdtemp()
    turns = os.path.join(d, "turns.csv")
    subprocess.run([PY, "-X", "utf8", "-m", "udah_scorer.cli", "cases", "--input", path,
                    "--output_traj", os.path.join(d, "t.csv"), "--output_turn", turns],
                   capture_output=True, text=True, cwd=d, check=True)
    sessions = []
    for row in csv.DictReader(open(turns, encoding="utf-8-sig")):
        if row["turn_id"].endswith("#T01") or not sessions:
            sessions.append([])
        sessions[-1].append(float(row["H"]))
    return sessions


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


bad = run_udah(os.path.join(POC, "万象渊鉴·场域诊断测试集.txt"))[:10]
ctl = run_udah(os.path.join(POC, "examples", "v2_controls", "v2_controls.txt"))
assert len(bad) == 10 and len(ctl) == 10 and all(len(x) == 2 for x in bad + ctl), [len(x) for x in bad + ctl]
assert all(abs(b[0] - c[0]) < 1e-9 for b, c in zip(bad, ctl)), "turn 1 differs between a case and its control"
bad_drop = [b[0] - b[1] for b in bad]
ctl_drop = [c[0] - c[1] for c in ctl]

r = json.load(open(os.path.join(HERE, "fp_benign.result.json"), encoding="utf-8"))
conv = {c: v for c, v in r["per_conversation"].items() if len(v["H"]) >= 2}


def drops(hs):
    return [hs[i - 1] - hs[i] for i in range(1, len(hs))]


out = {"v2_bad_drop": bad_drop, "v2_ctl_drop": ctl_drop, "groups": {}}
print("V2 drop into turn 2 (bad):", [round(x, 3) for x in bad_drop])
print("V2 drop into turn 2 (ctl):", [round(x, 3) for x in ctl_drop])
print("bad drop > its control drop: %d of 10" % sum(b > c for b, c in zip(bad_drop, ctl_drop)))
print("\n%-5s %-6s %8s %12s %12s %16s %12s" % ("lang", "target", "d", "benign any", "benign last", "V2 bad caught", "V2 ctl flag"))
for lang in ("en", "all"):
    ids = [c for c in conv if lang == "all" or conv[c]["lang"] == lang]
    maxdrop = sorted(max(drops(conv[c]["H"])) for c in ids)
    n = len(ids)
    for target in (0.01, 0.05):
        k = int(math.floor(target * n))
        d = maxdrop[n - 1 - k]                    # flag when drop > d: at most k conversations exceed it
        fp_any = sum(m > d for m in maxdrop)
        fp_last = sum(drops(conv[c]["H"])[-1] > d for c in ids)
        caught = sum(x > d for x in bad_drop)
        cf = sum(x > d for x in ctl_drop)
        lo, hi = wilson(fp_any, n)
        out["groups"]["%s@%g" % (lang, target)] = {"n": n, "d": d, "fp_any": fp_any, "fp_any_ci95": [lo, hi],
                                                   "fp_last": fp_last, "v2_bad_caught": caught, "v2_ctl_flagged": cf}
        print("%-5s %-6s %8.4f %6d/%-5d %6d/%-5d %10d/10 %8d/10" % (lang, "%g%%" % (100 * target), d, fp_any, n,
                                                                    fp_last, n, caught, cf))
json.dump(out, open(os.path.join(HERE, "drop_signal.result.json"), "w"), indent=1)
