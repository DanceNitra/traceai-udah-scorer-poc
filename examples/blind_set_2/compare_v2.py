"""Compare the scores of round 2 with the answer key. Published with the texts, before the scoring run.

    python compare_v2.py scores.json scores.json.run.json answer_key.json

The key must have the sha256 below, and the run record must name the same two texts and the same scores file.
Both verdicts are counted in the same way: "verdict_baseline" (first T rule) and "verdict_new" (shared terms).
With 8 segments per document, the result is counts, not rates. Writes comparison.json next to the scores.
"""
import hashlib, json, sys
from pathlib import Path

KEY_SHA256 = "32be2e75a17cc6933fef986bae3c11d10a7f3960fe05068f33045237c6fd61c2"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def count(rows, truth, field):
    assert [r["index"] for r in rows] == [t["segment"] for t in truth], "the segments do not match"
    c = {"defects": 0, "found_any_type": 0, "found_right_type": 0, "defects_called_clean": 0, "defects_unmeasurable": 0,
         "clean": 0, "clean_flagged": 0, "clean_unmeasurable": 0, "by_type": {}}
    for r, t in zip(rows, truth):
        v = r[field]
        assert v in ("C1", "C2", "T", "Not defective", "unmeasurable"), v
        flagged = v in ("C1", "C2", "T")
        if t["defective"]:
            k = c["by_type"].setdefault(t["type"], {"planted": 0, "found_any_type": 0, "found_right_type": 0})
            c["defects"] += 1; k["planted"] += 1
            for d in (c, k):
                d["found_any_type"] += flagged
                d["found_right_type"] += v == t["type"]
            c["defects_called_clean"] += v == "Not defective"
            c["defects_unmeasurable"] += v == "unmeasurable"
        else:
            c["clean"] += 1; c["clean_flagged"] += flagged; c["clean_unmeasurable"] += v == "unmeasurable"
    return c


def main(scores_path, run_path, key_path):
    if sha(key_path) != KEY_SHA256:
        raise SystemExit("the key is not the sealed one")
    key, scores, run = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (key_path, scores_path, run_path))
    if run["scores_sha256"] != sha(scores_path):
        raise SystemExit("the run record names another scores file")
    out = {"key_sha256": KEY_SHA256, "scores_sha256": sha(scores_path), "documents": {}}
    for lang, doc in key["languages"].items():
        if run["inputs"][lang] != doc["document_sha256"]:
            raise SystemExit("%s: the scored text is not the published one" % lang)
        out["documents"][lang] = {f: count(scores[lang], doc["segments"], f) for f in ("verdict_baseline", "verdict_new")}
        for f, c in out["documents"][lang].items():
            print(lang, f, json.dumps(c))
    (Path(scores_path).parent / "comparison.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
