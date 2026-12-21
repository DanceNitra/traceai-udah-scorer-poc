"""Score one T rule on the articles of select_round3.py.

    python score_round3.py round3.json --rule B --out result.json

Share = the part of a segment's 10 top terms that occur in another segment. T means a share under 0.15.
  frozen  the shared terms rule of blind_test_rules_v2: compare with the nearest earlier segment that is not T
  A       the same, with small letters on both sides
  B       A, but compare with every other segment of the document and use the best share

Two figures per language:
  clean flagged   documents as published: segments with T, of the segments after the first one
  replaced found  one segment replaced: documents in which that segment gets T
A language passes when clean flagged is 20% or less and replaced found is 80% or more.
The 95% interval comes from 10000 random draws of whole documents.
"""
import argparse, functools, hashlib, json, random
import udah_scorer
from udah_scorer import multilingual, trajectory_v3_ultra as core

TERMS, LIMIT, DRAWS = 10, 0.15, 10000
MAX_CLEAN, MIN_FOUND = 20, 80             # percent
ENGINE = {"multilingual.py": "f0e1f0051468a2b10e21116ba977e3446435a0d300a5afee59addc75cfde30e1",
          "trajectory_v3_ultra.py": "37a2c0318679136a278a040406a13df771a514dfaf263e19005bd58fd51e2679"}      # udah-scorer 0.2.1 from PyPI
prepare = functools.lru_cache(None)(lambda t: multilingual.prepare(t, TERMS))


def share(a, b, small):
    terms, text = prepare(a)[1], prepare(b)[0]
    if small: text = text.lower()
    return sum(t in text for t in terms) / len(terms) if terms else None


def verdicts(doc, rule):
    """True = T for each segment. A segment without terms gets no T."""
    assert len(doc) >= 2, "a document needs 2 segments"
    if rule == "B":
        s = [[share(t, u, True) for j, u in enumerate(doc) if j != i] for i, t in enumerate(doc)]
        return [x[0] is not None and max(x) < LIMIT for x in s]
    out, ref = [False], doc[0]
    for t in doc[1:]:
        s = share(t, ref, rule == "A")
        out.append(s is not None and s < LIMIT)
        if not out[-1]: ref = t
    return out


def interval(pairs, rnd):
    r = []
    for _ in range(DRAWS):
        d = rnd.choices(pairs, k=len(pairs)); r.append(sum(x for x, _ in d) / sum(n for _, n in d))
    r.sort(); return [round(r[int(DRAWS * q)], 3) for q in (0.025, 0.975)]


def score(docs, rule, seed=0):
    clean, found = [], []
    for d in docs:
        v = verdicts(d["segments"], rule); clean.append((sum(v[1:]), len(v) - 1))
        i = d["replaced"]["segment"] - 1; t = list(d["segments"]); t[i] = d["replaced"]["text"]
        found.append((int(verdicts(t, rule)[i]), 1))
    out = {"documents": len(docs)}
    for k, p in (("clean_flagged", clean), ("replaced_found", found)):
        a, n = sum(x for x, _ in p), sum(m for _, m in p)
        out[k] = {"count": a, "of": n, "share": round(a / n, 3), "interval_95": interval(p, random.Random(seed))}
    c, f = out["clean_flagged"], out["replaced_found"]
    out["passes"] = c["count"] * 100 <= MAX_CLEAN * c["of"] and f["count"] * 100 >= MIN_FOUND * f["of"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("articles"); ap.add_argument("--rule", choices=("frozen", "A", "B"), required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    here = {n: hashlib.sha256(open(m.__file__, "rb").read().replace(b"\r\n", b"\n")).hexdigest() for n, m in zip(ENGINE, (multilingual, core))}
    if here != ENGINE: raise SystemExit("BLOCKED: the engine files are not those of udah-scorer 0.2.1, this is " + udah_scorer.__version__)
    raw = open(a.articles, "rb").read(); data = json.loads(raw.decode("utf-8"))
    out = {"articles_sha256": hashlib.sha256(raw).hexdigest(), "window": data["window"], "drand_round": data["drand_round"], "rule": a.rule,
           "engine": udah_scorer.__version__, "languages": {l: score(v["documents"], a.rule) for l, v in data["languages"].items()}}
    open(a.out, "w", encoding="utf-8", newline="\n").write(json.dumps(out, indent=1) + "\n")
    for l, r in out["languages"].items(): print(a.rule, l, r)


if __name__ == "__main__":
    main()
