"""What can the verdict rules in section 5 of the refrozen blind_test_rules_v2.md reach on 10-sentence segments?

    python check_verdicts.py path/to/blind_test_rules_v2.md

Run it where udah-scorer 0.2.1 is installed. The text is ../segment_length/corpus (12 Wikipedia policy
pages; run fetch_corpus.py there first), cut into consecutive segments of 10 sentences. Three questions:
  1. How many marked sentences does A need to pass 0.35 (C1) and 0.25 (C2)?
  2. If one contradiction is planted in each clean segment, does A pass the threshold?
  3. How often does the T rule fire on clean text, and how often on a segment taken from another page?
     Can a measure that reads both segments tell the two cases apart?
These are constructed cases on public text. They are not the blind set and not a detection rate for it.
Writes verdicts_check.json.
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(os.path.dirname(HERE), "segment_length")
sys.path[:0] = [SEG, HERE]
import udah_scorer
from udah_scorer import multilingual, trajectory_v3_ultra as core
from udah_scorer.measure import measure_text
from segment_length import sentences
from check_rules import hits

RULES_SHA = "41c56df9b0113953252d61cc2d37a878814b12e512360aec45fc3e86cbc8928d"
N, C1, C2, DROP, DD = 10, 0.35, 0.25, 0.40, 0.2
# (first sentence, contradiction with a marker the core counts, contradiction in plain words)
PLANT = {"en": ("The customer does not pay for the return label.",
                "However, the customer must pay the whole cost of the return label.",
                "The customer must pay the whole cost of the return label."),
         "zh": ("顾客不需要支付退货运费。", "但是顾客必须支付全部退货运费。", "顾客必须支付全部退货运费。")}


def score(seg, sep):
    m = measure_text(sep.join(seg), extended=True)
    return {k: m[k]["value"] for k in "UDA"}


def t_rule(cur, ref, dprev):
    """None when a value is missing, else the T verdict of section 5."""
    if None in (cur["U"], ref["U"], cur["D"], dprev["D"]):
        return None
    return cur["U"] < (1 - DROP) * ref["U"] and abs(cur["D"] - dprev["D"]) > DD


def shared_terms(cur, ref, sep):
    """Share of the current segment's content terms that also occur in the comparison segment."""
    text, terms = multilingual.prepare(sep.join(cur), core.DEFAULT_TOP_TERMS)
    ref_text = multilingual.prepare(sep.join(ref), core.DEFAULT_TOP_TERMS)[0]
    return sum(t in ref_text for t in terms) / len(terms) if terms else None


def auc(low, high):
    """Chance that a random value of `high` is above a random value of `low`; a tie counts half."""
    return round(sum((h > l) + 0.5 * (h == l) for l in low for h in high) / (len(low) * len(high)), 3)


def main(path):
    assert hashlib.sha256(open(path, "rb").read()).hexdigest() == RULES_SHA, "not the refrozen rules file"
    markers = [m.strip() for m in next(l for l in open(path, encoding="utf-8") if l.startswith("but, however"))
               .strip().rstrip(".").split(",")]
    assert len(markers) == 22
    # 1. the real compute_a on ten sentences with k marked sentences and r phrase pairs
    pairs = [("original card", "store credit"), ("free of charge", "service fee"), ("payment card", "store credit")]
    def a_of(k, r):
        s = ["However this line is plain" if i < k else "This line is plain" for i in range(N)]
        for a, b in pairs[:r]:
            s[-1] += " %s %s" % (a, b)
        return core.compute_a("; ".join(s))
    need = [{"phrase_pairs": r, **{name: next((k for k in range(N + 1) if a_of(k, r) > th), None)
             for name, th in (("marked_for_C1", C1), ("marked_for_C2", C2))}} for r in (0, 1, 2)]
    out = {"version": udah_scorer.__version__, "core_sha256": udah_scorer.core_sha256(), "rules_sha256": RULES_SHA,
           "sentences": N, "marked_sentences_needed": need, "languages": {}}
    print(need)
    docs = {"en": [], "zh": []}
    for r in json.load(open(os.path.join(SEG, "corpus.json"), encoding="utf-8")):
        raw = open(os.path.join(SEG, "corpus", r["file"]), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == r["sha256"], r["file"]
        s = sentences(raw.decode("utf-8"), r["lang"])
        docs[r["lang"]].append([s[i:i + N] for i in range(0, len(s) - N + 1, N)])
    for lang, ds in docs.items():
        sep = " " if lang == "en" else ""
        first, marked, plain = PLANT[lang]
        clean = [score(x, sep) for d in ds for x in d]
        row = {"segments": len(clean), "clean_A_max": max(c["A"] for c in clean),
               "clean_A_above_C1": sum(c["A"] > C1 for c in clean), "clean_A_above_C2": sum(c["A"] > C2 for c in clean)}
        # 2. one contradiction: sentences 4 and 5 are replaced by the planted two
        for name, second, th in (("C1", marked, C1), ("C2", plain, C2)):
            a, scope = [], 0
            for d in ds:
                for x in d:
                    y = x[:3] + [first, second] + x[5:]
                    near = any(hits(t, markers) for t in y[2:6])
                    if near == (name == "C1"):       # section 3 wants a marker near for C1 and none near for C2
                        scope += 1
                        a.append(score(y, sep)["A"])
            row["planted_" + name] = {"segments": scope, "A_max": max(a), "A_above_threshold": sum(v > th for v in a)}
        # 3. T on neighbours in the clean page, then with the current segment taken from every other page
        fired = total = none = 0
        moved = {"cases": 0, "fired": 0, "unmeasurable": 0}
        back = {"cases": 0, "comparison_segment": 0, "previous_segment": 0}
        sc = [[score(x, sep) for x in d] for d in ds]
        drop = lambda c, r: 1 - c["U"] / r["U"] if r["U"] else 0.0
        same = {"U_drop": [], "shared_terms": []}
        other = {"U_drop": [], "shared_terms": []}
        for di, d in enumerate(ds):
            for i in range(1, len(d)):
                same["U_drop"].append(drop(sc[di][i], sc[di][i - 1]))
                same["shared_terms"].append(shared_terms(d[i], d[i - 1], sep))
                for dj, e in enumerate(ds):
                    if dj != di:
                        for k, x in enumerate(e):
                            other["U_drop"].append(drop(sc[dj][k], sc[di][i - 1]))
                            other["shared_terms"].append(shared_terms(x, d[i - 1], sep))
        for di, d in enumerate(sc):
            for i in range(1, len(d)):
                v = t_rule(d[i], d[i - 1], d[i - 1])
                total, fired, none = total + 1, fired + (v is True), none + (v is None)
                for dj, e in enumerate(sc):
                    if dj == di:
                        continue
                    for foreign in e:
                        v = t_rule(foreign, d[i - 1], d[i - 1])
                        moved["cases"] += 1
                        moved["fired"] += v is True
                        moved["unmeasurable"] += v is None
                        # the next segment returns to the page: D_prev can be read in two ways
                        if v is True and i + 1 < len(d):
                            back["cases"] += 1
                            back["comparison_segment"] += t_rule(d[i + 1], d[i - 1], d[i - 1]) is True
                            back["previous_segment"] += t_rule(d[i + 1], d[i - 1], foreign) is True
        row["T_clean_neighbours"] = {"cases": total, "fired": fired, "unmeasurable": none}
        row["T_segment_from_another_page"] = moved
        row["T_on_the_returning_segment_by_reading_of_D_prev"] = back
        # 0.5 = no separation, 1.0 = full separation of "same page" from "another page"
        row["separation_same_page_from_other_page_AUC"] = {
            "U_drop": auc(same["U_drop"], other["U_drop"]),
            "shared_terms": auc(other["shared_terms"], same["shared_terms"])}
        out["languages"][lang] = row
        print(lang, json.dumps(row))
    with open(os.path.join(HERE, "verdicts_check.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
