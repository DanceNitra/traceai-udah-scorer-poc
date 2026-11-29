"""Held-out check of the two thresholds frozen on the oasst1 VALIDATION split.

The thresholds were chosen on the validation split (fp_benign.py, drop_signal.py), so their
false-positive rate there is 1 in 188 and 1 in 174 by construction. This script applies the
SAME numbers, unchanged, to the oasst1 TRAIN split, which played no part in choosing them:

  T_LAST = 0.2227   flag when H of the last assistant turn < T_LAST   (en 1 % on validation)
  D_DROP = 0.3148   flag when H drops by more than D_DROP between consecutive assistant turns
                    (all languages 1 % on validation, conversations with 2+ assistant turns)

and also the package default H < 0.3. English and Chinese only (the core's two languages).
Conversations are built exactly as in fp_benign.py (best-ranked path, deleted / failed review skipped).
Scoring: the udah-scorer 0.1.0 wheel through `udah cases`, in 4 parallel chunks (shared machine).

Usage: python heldout.py <udah python>
"""
import csv
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
PARQUET = os.path.join(HERE, "data", "oasst1_train.parquet")
PY = sys.argv[1]
T_LAST, D_DROP, DEFAULT = 0.2227, 0.3148, 0.3
LANGS = ("en", "zh")


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, c - h), min(1.0, c + h)]


rows = pq.read_table(PARQUET).to_pylist()
kids, roots = defaultdict(list), []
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
    if root["lang"] not in LANGS:
        continue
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
print("conversations to score: %d (en %d, zh %d)" % (len(cases), sum(v == "en" for v in lang_of.values()),
                                                     sum(v == "zh" for v in lang_of.values())), flush=True)


def score(chunk_idx, chunk):
    d = tempfile.mkdtemp()
    inp = os.path.join(d, "in.json")
    json.dump({"cases": chunk}, open(inp, "w", encoding="utf-8"), ensure_ascii=False)
    t0 = time.time()
    subprocess.run([PY, "-X", "utf8", "-m", "udah_scorer.cli", "cases", "--input", inp,
                    "--output_traj", os.path.join(d, "t.csv"), "--output_turn", os.path.join(d, "turns.csv")],
                   capture_output=True, text=True, cwd=d, check=True)
    per = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(d, "turns.csv"), encoding="utf-8-sig")):
        per[r["session.id"]].append(float(r["H"]))
    print("chunk %d of 4 done: %d conversations, %.0f s" % (chunk_idx + 1, len(per), time.time() - t0), flush=True)
    return per


chunks = [cases[i::4] for i in range(4)]
per = {}
with ThreadPoolExecutor(4) as ex:
    for p in ex.map(lambda a: score(*a), enumerate(chunks)):
        per.update(p)
missing = [c["case_id"] for c in cases if c["case_id"] not in per]
assert not missing, "not scored: %d" % len(missing)

out = {"corpus": "OpenAssistant/oasst1 train (held out)", "T_LAST": T_LAST, "D_DROP": D_DROP, "groups": {}}
print("\n%-5s %6s %22s %22s %8s %22s" % ("lang", "convs", "H<0.3 last", "H<0.2227 last", "2+turns", "drop>0.3148 any"))
for lang in LANGS:
    ids = [c for c in per if lang_of[c] == lang]
    multi = [c for c in ids if len(per[c]) >= 2]
    k_def = sum(per[c][-1] < DEFAULT for c in ids)
    k_last = sum(per[c][-1] < T_LAST for c in ids)
    k_drop = sum(max(per[c][i - 1] - per[c][i] for i in range(1, len(per[c]))) > D_DROP for c in multi)
    g = {"n": len(ids), "default_fp": k_def, "default_ci95": wilson(k_def, len(ids)),
         "last_fp": k_last, "last_ci95": wilson(k_last, len(ids)),
         "n_multi": len(multi), "drop_fp": k_drop, "drop_ci95": wilson(k_drop, len(multi)) if multi else None}
    out["groups"][lang] = g
    f = lambda k, n, ci: "%d (%.1f%%, %.1f-%.1f)" % (k, 100 * k / n, 100 * ci[0], 100 * ci[1])
    print("%-5s %6d %22s %22s %8d %22s" % (lang, len(ids), f(k_def, len(ids), g["default_ci95"]),
                                           f(k_last, len(ids), g["last_ci95"]), len(multi),
                                           f(k_drop, len(multi), g["drop_ci95"])))
json.dump(out, open(os.path.join(HERE, "heldout.result.json"), "w"), indent=1)
