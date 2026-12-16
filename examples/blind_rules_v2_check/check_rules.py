"""Can the frozen definitions in blind_test_rules_v2.md be applied without a gap to ordinary policy text?

    python check_rules.py path/to/blind_test_rules_v2.md

Run it where udah-scorer is installed. The corpus is ../segment_length (12 Wikipedia policy pages, clean
prose, no planted defect; run fetch_corpus.py there first). Each page is cut into consecutive segments of
10 sentences with the same splitter as segment_length.py. Nothing here is a detection result.
Writes rules_check.json.
"""
import hashlib, itertools, json, os, re, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(os.path.dirname(HERE), "segment_length")
sys.path.insert(0, SEG)
import udah_scorer
from udah_scorer import trajectory_v3_ultra as core
from udah_scorer.measure import measure_text
from segment_length import sentences

RULES_SHA = "120c70a2e6b925ceb7fe10c86806b68bcde1b9171a09880584a3c53af1d737c4"
N = 10
RANGE = {"en": (1200, 1600), "zh": (800, 1200)}


def hits(sentence, markers):
    low = sentence.lower()
    return [m for m in markers if (re.search(r"\b" + re.escape(m) + r"\b", low) if m.isascii() else m in sentence)]


def main(path):
    raw = open(path, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == RULES_SHA, "not the frozen rules file"
    text = raw.decode("utf-8")
    line = next(l for l in text.split("\n") if l.startswith("but, however"))
    markers = [m.strip() for m in line.rstrip(" .").split(",")]
    core_set = set(core.ADVERSARIAL_MARKERS)
    # the core matches by substring, so a marker also counts when it contains a core marker
    unseen = [m for m in markers if core.compute_a(("x %s y." if m.isascii() else "甲%s乙。") % m) == 0.0]
    out = {"version": udah_scorer.__version__, "core_sha256": udah_scorer.core_sha256(), "rules_sha256": RULES_SHA,
           "markers": markers, "markers_core_A_does_not_count": unseen, "languages": {}}
    corpus = json.load(open(os.path.join(SEG, "corpus.json"), encoding="utf-8"))
    segs = {"en": [], "zh": []}
    for r in corpus:
        b = open(os.path.join(SEG, "corpus", r["file"]), "rb").read()
        assert hashlib.sha256(b).hexdigest() == r["sha256"], r["file"]
        s = sentences(b.decode("utf-8"), r["lang"])
        segs[r["lang"]] += [s[i:i + N] for i in range(0, len(s) - N + 1, N)]
    for lang, ss in segs.items():
        sep, (lo, hi) = (" " if lang == "en" else ""), RANGE[lang]
        chars = [len(sep.join(x)) for x in ss]
        pairs = {"C1": 0, "C2": 0, "neither": 0}
        with_marker, counts = 0, {}
        for x in ss:
            h = [hits(t, markers) for t in x]
            for m in itertools.chain(*h):
                counts[m] = counts.get(m, 0) + 1
            at = {i for i, v in enumerate(h) if v}
            with_marker += bool(at)
            # place a contradiction on every pair of sentences (i, j): which definition covers it?
            for i, j in itertools.combinations(range(N), 2):
                near = {i - 1, i, i + 1, j - 1, j, j + 1}
                pairs["C2" if not at else "C1" if at & near else "neither"] += 1
        u = [measure_text(sep.join(x), extended=True)["U"]["confidence"] for x in ss]
        total = sum(pairs.values())
        row = {"segments": len(ss), "chars_median": st.median(chars), "chars_min": min(chars), "chars_max": max(chars),
               "chars_per_sentence_median": st.median(len(t) for x in ss for t in x),
               "range": [lo, hi], "below_range": sum(c < lo for c in chars), "in_range": sum(lo <= c <= hi for c in chars),
               "above_range": sum(c > hi for c in chars), "U_high": u.count("high"),
               "U_high_in_range": sum(a == "high" and lo <= c <= hi for a, c in zip(u, chars)),
               "U_high_below_range": sum(a == "high" and c < lo for a, c in zip(u, chars)),
               "segments_with_marker": with_marker, "marker_counts": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
               "pair_positions": total, "pairs": pairs, "pairs_neither_share": round(pairs["neither"] / total, 4)}
        out["languages"][lang] = row
        print(lang, json.dumps(row, ensure_ascii=False))
    print("markers", len(markers), "not counted by the core's A:", unseen)
    with open(os.path.join(HERE, "rules_check.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
