"""How does the number of sentences in a segment change what U, D and A can measure?

    python fetch_corpus.py && python segment_length.py

Run it where udah-scorer 0.2.0 is installed. The corpus is clean policy prose, with no planted defect.
Each document is cut into consecutive, non-overlapping segments of n sentences, and each segment is
scored with measure_text(segment, extended=True), as in the blind test. Nothing here is a detection
result. The script writes segment_length.json.
"""
import hashlib, json, os, re, statistics as st, sys

import udah_scorer
from udah_scorer import multilingual, trajectory_v3_ultra as core
from udah_scorer.measure import measure_text

HERE = os.path.dirname(os.path.abspath(__file__))
LENGTHS = (5, 8, 10, 12, 15, 20, 30)
MARKED = {"en": "However, the refund is paid only as store credit.", "zh": "但是退款只会以购物积分的形式发放。"}
C1, C2, R_D = 0.35, 0.25, 0.12


def sentences(text, lang):
    lines = (multilingual.presplit(text) if lang == "en" else text).split("\n")
    out = []
    for line in lines:
        out += [s.strip() for s in re.findall(r"[^。！？；!?;]+[。！？；!?;]*[”』」）\"]*", line) if core.split_sentences(s)]
    return out


def main():
    corpus = json.load(open(os.path.join(HERE, "corpus.json"), encoding="utf-8"))
    docs = {}
    for r in corpus:
        raw = open(os.path.join(HERE, "corpus", r["file"]), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == r["sha256"], r["file"]
        docs.setdefault(r["lang"], []).append(sentences(raw.decode("utf-8"), r["lang"]))
    out = {"version": udah_scorer.__version__, "core_sha256": udah_scorer.core_sha256(),
           "corpus": corpus, "sentences": {k: sum(map(len, v)) for k, v in docs.items()}, "rows": []}
    for lang, ds in docs.items():
        sep = " " if lang == "en" else ""
        for n in LENGTHS:
            ms, a_marked, size, exact = [], [], [], 0
            for d in ds:
                for i in range(0, len(d) - n + 1, n):
                    seg = d[i:i + n]
                    m = measure_text(sep.join(seg), extended=True)
                    ms.append(m)
                    exact += m["U"]["provenance"]["n_sentences"] == n
                    size.append(len(sep.join(seg).split()) if lang == "en" else len(sep.join(seg)))
                    if core.compute_a("\n".join(seg)) == 0.0:
                        seg = seg[:n // 2] + [MARKED[lang]] + seg[n // 2 + 1:]
                        a_marked.append(measure_text(sep.join(seg), extended=True)["A"]["value"])
            conf = lambda k, c: sum(m[k]["confidence"] == c for m in ms)
            dv = [m["D"]["value"] for m in ms if m["D"]["value"] is not None]
            av = [m["A"]["value"] for m in ms if m["A"]["value"] is not None]
            row = {"lang": lang, "sentences": n, "segments": len(ms), "exact_sentence_count": exact,
                   "median_size": st.median(size), "size_unit": "words" if lang == "en" else "characters",
                   "U_high": conf("U", "high"), "U_degraded": conf("U", "degraded"), "U_failed": conf("U", "failed"),
                   "D_high": conf("D", "high"), "D_below_0.12": sum(x < R_D for x in dv), "D_median": round(st.median(dv), 4),
                   "A_max": max(av), "A_above_0.25": sum(x > C2 for x in av), "A_above_0.35": sum(x > C1 for x in av),
                   "one_marked_sentence": {"segments": len(a_marked), "A_min": min(a_marked, default=None), "A_max": max(a_marked, default=None)}}
            out["rows"].append(row)
            print(json.dumps({k: v for k, v in row.items() if k != "size_unit"}), flush=True)
    # what the A formula allows: 0.6 * marked sentences / sentences + 0.4 * min(1, 0.3 * phrase pairs)
    a = lambda n, k, r: min(1.0, 0.6 * k / n + 0.4 * min(1.0, 0.3 * r))
    out["A_formula"] = [{"sentences": n, "one_marked": round(a(n, 1, 0), 4), "one_marked_one_pair": round(a(n, 1, 1), 4),
                         "marked_needed_for_C1": next(k for k in range(n + 1) if a(n, k, 0) > C1),
                         "marked_needed_for_C1_with_one_pair": next(k for k in range(n + 1) if a(n, k, 1) > C1)} for n in LENGTHS]
    out["contradiction_pairs"] = core.CONTRADICTION_RULES
    out["adversarial_markers"] = core.ADVERSARIAL_MARKERS
    for r in out["A_formula"]:
        print(r)
    with open(os.path.join(HERE, "segment_length.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())
