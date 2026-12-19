"""What lowers false T verdicts? Development data only: the 12 policy pages and Global Voices posts published before 2016.

One segment (10 sentences) of a document is replaced by one of another document of the same source. found = the replaced
segment gets T; false = T on the other compared segments. Rule: share of the segment's top terms found in the reference < threshold.
"""
import functools, json, os, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
import re
from udah_scorer import multilingual, trajectory_v3_ultra as core

def sentences(text, lang):          # as in ../segment_length/segment_length.py
    lines = (multilingual.presplit(text) if lang == "en" else text).split("\n")
    out = []
    for line in lines:
        out += [s.strip() for s in re.findall(r"[^。！？；!?;]+[。！？；!?;]*[”』」）\"]*", line) if core.split_sentences(s)]
    return out

N, SEG = 10, HERE.parent / "segment_length"
GRID = [x / 100 for x in range(5, 75, 5)]
prep = functools.lru_cache(None)(lambda t, k: multilingual.prepare(t, k))

@functools.lru_cache(None)
def share(a, b, k, low):
    terms, body = prep(a, k)[1], prep(b, k)[0]
    if low: body = body.lower()
    return sum(x in body for x in terms) / len(terms) if terms else None

def verdicts(doc, k, low, ref, thr):
    v = [False]
    if ref == "best of all other":
        v = []
        for i, t in enumerate(doc):
            s = [share(t, u, k, low) for j, u in enumerate(doc) if j != i]
            v.append(s[0] is not None and max(s) < thr)
        return v
    for i in range(1, len(doc)):
        pool = [j for j in range(i) if not v[j]]
        if ref == "nearest earlier": pool = pool[-1:]
        s = [share(doc[i], doc[j], k, low) for j in pool]
        v.append(s[0] is not None and max(s) < thr)
    return v

def load():
    docs = {}
    for r in json.load(open(SEG / "corpus.json", encoding="utf-8")):
        docs.setdefault(("policy pages", r["lang"]), []).append(sentences((SEG / "corpus" / r["file"]).read_bytes().decode("utf-8"), r["lang"]))
    for l, ps in json.load(open(HERE / "gv_dev.json", encoding="utf-8")).items():
        for p in ps: docs.setdefault(("Global Voices before 2016", l), []).append(sentences("\n".join(p["paragraphs"]), l))
    out = {}
    for (src, l), ds in docs.items():
        sep = " " if l == "en" else ""
        seg = [[sep.join(s[i:i + N]) for i in range(0, len(s) - N + 1, N)] for s in ds]
        out[src, l] = [d for d in seg if len(d) >= 3]
        print(src, l, "documents", len(ds), "with 3+ segments", len(out[src, l]), "segments", sum(map(len, out[src, l])), flush=True)
    return out

def main():
    rows = []
    for (src, l), ds in load().items():
        rnd = random.Random(20261219); cases = []
        for di, d in enumerate(ds):
            for i in range(1, len(d)):
                for e in rnd.sample([x for j, x in enumerate(ds) if j != di], min(5, len(ds) - 1)):
                    t = list(d); t[i] = rnd.choice(e); cases.append((t, i))
        for k in (10, 20, 40):
            for low in (False, True):
                for ref in ("nearest earlier", "best of all earlier", "best of all other"):
                    for thr in GRID:
                        f = o = fo = 0
                        for t, i in cases:
                            v = verdicts(t, k, low, ref, thr); f += v[i]; fo += sum(v) - v[i]; o += len(t) - 2
                        cl = sum(sum(verdicts(d, k, low, ref, thr)) for d in ds)
                        rows.append({"source": src, "lang": l, "terms": k, "lowercase": low, "reference": ref, "threshold": thr, "cases": len(cases),
                                     "found": f, "other": o, "false": fo, "clean_flagged": cl, "clean_compared": sum(len(d) - 1 for d in ds)})
            print(src, l, k, "done", flush=True)
    json.dump(rows, open(HERE / "false_t.json", "w", encoding="utf-8", newline="\n"), indent=0)

if __name__ == "__main__":
    main()
