"""The distribution of "shared terms" on public text, so that a threshold for a second T rule can be chosen.

    python shared_terms.py

Run it where udah-scorer 0.2.1 is installed, after ../segment_length/fetch_corpus.py. Segments of 10 sentences,
as in check_verdicts.py. Shared terms = the share of the current segment's content terms (extended=True, default
top_terms) that also occur, as a substring, in the comparison segment.
  same page     segment i against segment i-1 of the same page
  another page  a segment of every other page against segment i-1
  returning     segment i+1 of the page against segment i, when segment i was replaced by one from another page
A T rule of the form "shared terms < threshold" is counted for a grid of thresholds. Nothing here comes from a
blind set. Writes shared_terms.json.
"""
import hashlib, json, os, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(os.path.dirname(HERE), "segment_length")
sys.path[:0] = [SEG, HERE]
import udah_scorer
from udah_scorer import multilingual, trajectory_v3_ultra as core
from segment_length import sentences
from check_verdicts import N, auc

GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]


def main():
    docs = {"en": [], "zh": []}
    for r in json.load(open(os.path.join(SEG, "corpus.json"), encoding="utf-8")):
        raw = open(os.path.join(SEG, "corpus", r["file"]), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == r["sha256"], r["file"]
        s = sentences(raw.decode("utf-8"), r["lang"])
        sep = " " if r["lang"] == "en" else ""
        docs[r["lang"]].append([multilingual.prepare(sep.join(s[i:i + N]), core.DEFAULT_TOP_TERMS)
                                for i in range(0, len(s) - N + 1, N)])
    out = {"version": udah_scorer.__version__, "core_sha256": udah_scorer.core_sha256(), "sentences": N,
           "top_terms": core.DEFAULT_TOP_TERMS, "rule": "T when shared_terms < threshold", "languages": {}}
    share = lambda cur, ref: sum(t in ref[0] for t in cur[1]) / len(cur[1])
    for lang, ds in docs.items():
        assert all(x[1] for d in ds for x in d), "a segment without terms"
        same, other, back, pages = [], [], [], []
        for di, d in enumerate(ds):
            mine = {"same": [share(d[i], d[i - 1]) for i in range(1, len(d))], "other": []}
            for i in range(1, len(d)):
                for dj, e in enumerate(ds):
                    if dj != di:
                        mine["other"] += [share(x, d[i - 1]) for x in e]
                        if i + 1 < len(d):
                            back += [share(d[i + 1], x) for x in e]
            same += mine["same"]; other += mine["other"]; pages.append(mine)
        # with the nearest earlier segment that is not T, the returning segment is compared inside its own page
        skip = [share(d[i + 1], d[i - 1]) for d in ds for i in range(1, len(d) - 1)]
        q = lambda v: dict(zip(("p05", "p10", "p25", "p50", "p75", "p90", "p95"),
                               (round(st.quantiles(v, n=20, method="inclusive")[k - 1], 4) for k in (1, 2, 5, 10, 15, 18, 19))))
        rate = lambda v, t: round(sum(x < t for x in v) / len(v), 4)
        row = {"cases": {"same_page": len(same), "another_page": len(other), "returning_previous": len(back), "returning_not_T": len(skip)},
               "terms_per_segment_median": st.median(len(x[1]) for d in ds for x in d),
               "AUC": auc(other, same),
               "quantiles": {"same_page": q(same), "another_page": q(other)},
               "thresholds": [{"threshold": t, "clean_flagged": sum(x < t for x in same), "clean_flagged_share": rate(same, t),
                               "another_page_flagged_share": rate(other, t),
                               "returning_flagged_share_against_previous": rate(back, t),
                               "returning_flagged_share_against_nearest_not_T": rate(skip, t)} for t in GRID]}
        # leave one page out: pick the threshold with the best (hit - false alarm) on the other pages, count on this page
        lo = []
        for k, p in enumerate(pages):
            s = [x for j, o in enumerate(pages) if j != k for x in o["same"]]
            o_ = [x for j, o in enumerate(pages) if j != k for x in o["other"]]
            t = max(GRID, key=lambda g: rate(o_, g) - rate(s, g))
            lo.append({"threshold": t, "clean": len(p["same"]), "clean_flagged": sum(x < t for x in p["same"]),
                       "another_page_flagged_share": rate(p["other"], t)})
        row["leave_one_page_out"] = lo
        out["languages"][lang] = row
        print(lang, json.dumps({k: v for k, v in row.items() if k not in ("thresholds", "leave_one_page_out")}))
        for r in row["thresholds"]: print("  ", list(r.values()))
        for r in lo: print("   LOO", list(r.values()))
    with open(os.path.join(HERE, "shared_terms.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
