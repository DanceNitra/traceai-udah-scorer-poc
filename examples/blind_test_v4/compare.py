"""Compare blind-test verdicts with the answer key and write comparison.json.

Usage: python compare.py SCORES_JSON
SCORES_JSON is the scorer's result file (udah-scorer/tests/blind_test_scores.json upstream).
The key must hash to log entry 206; the script refuses otherwise.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY_SHA256 = "21d6451bb3c3ffb350a2290e2d21f9ffd783eabfc122e79f8dc4c951e94fb224"

raw_key = (HERE / "answer_key.json").read_bytes()
if hashlib.sha256(raw_key).hexdigest() != KEY_SHA256:
    raise SystemExit("answer_key.json does not match log entry 206")
key = json.loads(raw_key)
raw_scores = Path(sys.argv[1]).read_bytes()
scores = json.loads(raw_scores)

out = {"key_sha256": KEY_SHA256, "scores_sha256": hashlib.sha256(raw_scores).hexdigest(), "documents": {}}
for doc in scores["documents"]:
    lang = doc["doc"].lower()
    truth = {r["segment"]: r for r in key["languages"][lang]["segments"]}
    rows, c = [], {"defects": 0, "found": 0, "type_correct": 0, "missed": 0,
                   "defects_unmeasurable": 0, "clean": 0, "clean_flagged": 0, "clean_unmeasurable": 0}
    for s in doc["segments"]:
        t = truth[s["seg"]]
        verdict = s["verdict"]
        if t["defective"]:
            c["defects"] += 1
            if verdict == "defective":
                c["found"] += 1
                c["type_correct"] += s.get("defect_type") == t["type"]
            elif verdict == "unmeasurable":
                c["defects_unmeasurable"] += 1
            else:
                c["missed"] += 1
        else:
            c["clean"] += 1
            if verdict == "defective":
                c["clean_flagged"] += 1
            elif verdict == "unmeasurable":
                c["clean_unmeasurable"] += 1
        rows.append({"segment": s["seg"], "truth": t["type"] if t["defective"] else "clean",
                     "verdict": verdict, "type": s.get("defect_type")})
    out["documents"][lang] = {"counts": c, "segments": rows}

(HERE / "comparison.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
for lang, v in out["documents"].items():
    print(lang, v["counts"])
