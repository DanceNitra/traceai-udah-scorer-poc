"""Re-score the two blind documents and compare with the submitted scores.

    python rescore.py path/to/blind_test_scores.json

Run it in an environment where `udah_scorer` is importable. It splits each document on the segment
headers, runs `measure_text(segment, extended=True)` and compares U, D and A with the submitted
values at full precision. It also lists which contrast words of rule C1 occur in the documents.
It writes rescore.json. Exit code 1 means that at least one value differs.
"""
import hashlib
import json
import os
import re
import sys

import udah_scorer
from udah_scorer.measure import measure_text

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = ("trajectory_v3_ultra.py", "measure.py", "multilingual.py", "validity.py")


def sha_lf(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def main(path):
    with open(path, "rb") as f:
        raw = f.read()
    scores = json.loads(raw.decode("utf-8"))
    rule = scores["meta"]["rules"]["C1"]
    src = os.path.dirname(os.path.abspath(udah_scorer.__file__))
    out = {"scores_sha256": hashlib.sha256(raw).hexdigest(), "version": udah_scorer.__version__,
           "core_sha256": udah_scorer.core_sha256(),
           "module_sha256": {m: sha_lf(os.path.join(src, m)) for m in MODULES},
           "values_compared": 0, "differences": [], "contrast_words_present": {}}
    for doc in scores["documents"]:
        lang = doc["doc"].lower()
        with open(os.path.join(HERE, "blind_%s.txt" % lang), encoding="utf-8") as f:
            text = f.read()
        parts = re.split(r"\[(\d+)\]", text)
        segments = {int(parts[i]): parts[i + 1].strip() for i in range(1, len(parts), 2)}
        for row in doc["segments"]:
            got = measure_text(segments[row["seg"]], extended=True)
            for k in "UDA":
                out["values_compared"] += 1
                if got[k]["value"] != row[k]:
                    out["differences"].append([lang, row["seg"], k, got[k]["value"], row[k]])
        words = rule["contrast_words_" + lang]
        out["contrast_words_present"][lang] = [w for w in words if w in text.lower()]
    with open(os.path.join(HERE, "rescore.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 1 if out["differences"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
