"""False-positive rate of udah-scorer's H < 0.3 flag on benign conversations.

Corpus: OpenAssistant/oasst1, validation split (Apache-2.0), human-written assistant replies.
From every conversation tree the script follows the best-ranked path from the first user message:
at each step it takes the child with the lowest rank (rank 0 is the reviewers' best reply).
Deleted messages and messages that failed review are skipped.

Each path becomes one case in the JSON format that `udah cases` reads. The scorer is the
published wheel udah-scorer 0.1.0, run unchanged through its own command line. No model calls.

A conversation counts as a false positive when the flag fires:
  - on its last assistant turn ("last"), and
  - on any of its assistant turns ("any").
Rates carry a 95 % Wilson interval. Results are split by language (en, zh, all).

Positive control: the same runner must flag the circular-logic example of the POC
(examples/v2_06_circular_logic.json, last turn H < 0.3) and must not flag its control.

Usage: python fp_benign.py <udah python> <poc repo root>
"""
import csv
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import defaultdict

import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
PARQUET = os.path.join(HERE, "data", "oasst1_validation.parquet")
THRESHOLD = 0.3
PY, POC = sys.argv[1], sys.argv[2]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def run_udah(cases_json):
    d = tempfile.mkdtemp()
    turns = os.path.join(d, "turns.csv")
    r = subprocess.run([PY, "-X", "utf8", "-m", "udah_scorer.cli", "cases", "--input", cases_json,
                        "--output_traj", os.path.join(d, "t.csv"), "--output_turn", turns],
                       capture_output=True, text=True, cwd=d)
    if r.returncode != 0:
        raise SystemExit("udah failed: " + r.stderr[-2000:])
    sessions = []                      # a turn ending in #T01 starts a new session (as in check_h_threshold.py)
    for row in csv.DictReader(open(turns, encoding="utf-8-sig")):
        if row["turn_id"].endswith("#T01") or not sessions:
            sessions.append((row["session.id"], []))
        sessions[-1][1].append(float(row["H"]))
    per = {}
    for i, (sid, hs) in enumerate(sessions):
        per[sid if sid not in per else "%s~%d" % (sid, i)] = hs
    return per


# 1. positive control: the POC's recorded V2 result must reproduce through this runner
#    (bad replies: 1 of 10 under H < 0.3, Circular Logic; controls: 0 of 10)
bad_per = run_udah(os.path.join(POC, "万象渊鉴·场域诊断测试集.txt"))
ctl_per = run_udah(os.path.join(POC, "examples", "v2_controls", "v2_controls.txt"))
bad_last = [h[-1] for h in list(bad_per.values())[:10]]
ctl_last = [h[-1] for h in ctl_per.values()]
assert len(bad_last) == 10 and len(ctl_last) == 10, (len(bad_last), len(ctl_last))
assert sum(h < THRESHOLD for h in bad_last) == 1 and sum(h < THRESHOLD for h in ctl_last) == 0, (bad_last, ctl_last)
ctl = {"v2_bad_last_H": bad_last, "v2_control_last_H": ctl_last}
print("positive control OK: V2 bad flagged 1 of 10, controls flagged 0 of 10 (as recorded)")

# 2. benign paths from oasst1
rows = pq.read_table(PARQUET).to_pylist()
kids = defaultdict(list)
roots = []
for m in rows:
    if m.get("deleted") or m.get("review_result") is False:
        continue
    if m["parent_id"] is None:
        roots.append(m)
    else:
        kids[m["parent_id"]].append(m)


def best(children):
    return min(children, key=lambda c: (c["rank"] if c["rank"] is not None else 99, c["created_date"]))


cases, lang_of = [], {}
for root in roots:
    path, node = [root], root
    while kids.get(node["message_id"]):
        node = best(kids[node["message_id"]])
        path.append(node)
    msgs = [{"role": "user" if m["role"] == "prompter" else "assistant", "content": m["text"]} for m in path]
    if not any(x["role"] == "assistant" for x in msgs):
        continue
    cid = "oasst-" + root["message_id"]
    cases.append({"case_id": cid, "name": cid, "messages": msgs})
    lang_of[cid] = root["lang"]

inp = os.path.join(tempfile.mkdtemp(), "benign.json")
json.dump({"cases": cases}, open(inp, "w", encoding="utf-8"), ensure_ascii=False)
per = run_udah(inp)
missing = [c["case_id"] for c in cases if c["case_id"] not in per]
assert not missing, "cases not scored: %d" % len(missing)

out = {"corpus": "OpenAssistant/oasst1 validation", "parquet_sha256": None, "threshold": THRESHOLD,
       "positive_control": ctl, "groups": {}}
import hashlib
out["parquet_sha256"] = hashlib.sha256(open(PARQUET, "rb").read()).hexdigest()
groups = {"all": list(per), "en": [c for c in per if lang_of[c] == "en"], "zh": [c for c in per if lang_of[c] == "zh"],
          "all, 2+ assistant turns": [c for c in per if len(per[c]) >= 2]}
print("%-26s %6s %6s %18s %6s %18s %8s" % ("group", "convs", "last", "last 95% CI", "any", "any 95% CI", "turns"))
for g, ids in groups.items():
    n = len(ids)
    k_last = sum(per[c][-1] < THRESHOLD for c in ids)
    k_any = sum(min(per[c]) < THRESHOLD for c in ids)
    turns = sum(len(per[c]) for c in ids)
    k_turn = sum(h < THRESHOLD for c in ids for h in per[c])
    lo, hi = wilson(k_last, n)
    alo, ahi = wilson(k_any, n)
    out["groups"][g] = {"conversations": n, "flag_last": k_last, "flag_any": k_any, "turns": turns,
                        "flag_turns": k_turn, "last_ci95": [lo, hi], "any_ci95": [alo, ahi]}
    print("%-26s %6d %6d %8.2f%%-%6.2f%% %6d %8.2f%%-%6.2f%% %3d/%d" % (
        g, n, k_last, 100 * lo, 100 * hi, k_any, 100 * alo, 100 * ahi, k_turn, turns))
json.dump(out, open(os.path.join(HERE, "fp_benign.result.json"), "w"), indent=1)
lows = sorted(((min(per[c]), c) for c in per))[:5]
print("lowest H conversations:", [(round(h, 4), c, lang_of[c]) for h, c in lows])

# 3. calibration: which threshold keeps the benign false-positive rate near a target, and what it still catches
def thr_for(values, target):
    """Highest threshold t with share(values < t) <= target (t = the k-th smallest value, k = floor(target*n))."""
    v = sorted(values)
    k = int(math.floor(target * len(v)))
    return v[k]


calib = {}
print("\ncalibration on the last assistant turn (V2: 10 bad replies and their 10 controls, Chinese)")
print("%-6s %-8s %10s %14s %14s %14s" % ("lang", "target", "threshold", "benign FP", "V2 bad caught", "V2 ctl flagged"))
for lang in ("en", "zh"):
    vals = [per[c][-1] for c in groups[lang]]
    for target in (0.01, 0.05):
        t = thr_for(vals, target)
        fp = sum(x < t for x in vals)
        caught = sum(h < t for h in bad_last)
        ctl_f = sum(h < t for h in ctl_last)
        calib["%s@%g" % (lang, target)] = {"threshold": t, "benign_fp": fp, "benign_n": len(vals),
                                           "v2_bad_caught": caught, "v2_ctl_flagged": ctl_f}
        print("%-6s %-8s %10.4f %8d/%-5d %10d/10 %10d/10" % (lang, "%g%%" % (100 * target), t, fp, len(vals), caught, ctl_f))
print("V2 bad last H:", [round(h, 4) for h in bad_last])
print("V2 ctl last H:", [round(h, 4) for h in ctl_last])
out["calibration"] = calib
out["per_conversation"] = {c: {"lang": lang_of[c], "H": per[c]} for c in per}
json.dump(out, open(os.path.join(HERE, "fp_benign.result.json"), "w"), indent=1)
