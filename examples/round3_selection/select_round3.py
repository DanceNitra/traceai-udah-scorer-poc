"""Select the round 3 text: Global Voices articles (CC BY 3.0) and one replaced segment per document.

    python select_round3.py --round N --window dev  --documents 20  --out dev.json      # review: posts of 2014 and 2015
    python select_round3.py --round N --window test --documents 120 --out round3.json --frozen-at 2026-12-31T12:00:00+00:00
                                        # posts of 2009 to 2013, only after the rule is frozen

Everything random comes from drand round N (https://api.drand.sh/public/N), a public value that nobody knows before
its time. Publish N in the issue together with the hashes of the frozen files, with N later than the freeze. The script
checks the BLS signature of the round against the public key of the drand chain, and with --window test it stops when the
round is not later than --frozen-at.

1. The posts of the window are ordered by date. Random pages of 10 posts are read, with 10 seconds between requests,
   until each language has the number of documents.
2. The text is the paragraphs of the post. Scripts, figures, tables and block quotes are left out.
3. The text is cut into segments of 10 sentences, one sentence per line, as udah-scorer 0.2.1 counts them. A rest of
   fewer than 10 is dropped. The engine also counts a closing quote that stands alone; this script does not.
   A document is used when it has 3 segments or more, every segment counts as 10, and over half of its letters belong
   to its language.
4. In each document, one segment (not the first) gets a replacement: a random segment of another selected document.

The output has each document as published ("segments") and the replacement ("replaced"). A rule is scored on both
versions: flags on the published one are false alarms, and a flag on the replaced segment is a hit.
"""
import argparse, concurrent.futures, hashlib, html, json, random, re, sys, time, urllib.request
from datetime import datetime, timezone
import udah_scorer
from py_ecc.bls import G2Basic      # py_ecc 8.0.0, only for the signature of drand
from udah_scorer import multilingual, trajectory_v3_ultra as core

N, PER_PAGE, DELAY = 10, 10, 10
HOSTS = {"en": "globalvoices.org", "zh": "zhs.globalvoices.org"}
WINDOWS = {"dev": ("2013-12-31T23:59:59", "2016-01-01T00:00:00"), "test": ("2008-12-31T23:59:59", "2014-01-01T00:00:00")}
GENESIS, PERIOD = 1595431050, 30          # chain 8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce
PUBLIC_KEY = "868f005eb8e6e4ca0a47c8a77ceaa5309a47978a7c71bc5cce96366b5d7a569937c529eeda66c7293784a9402801af31"


def get(url):
    for k in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "corpus-check"}), timeout=60)
            return json.load(r), r.headers
        except Exception as e:
            print("retry", k, e, file=sys.stderr, flush=True); time.sleep(DELAY)
    raise SystemExit("BLOCKED: no answer from " + url.split("?")[0])


def drand_ok(b, n):                 # scheme pedersen-bls-chained: the message is sha256(previous signature + round)
    sig = bytes.fromhex(b["signature"])
    message = hashlib.sha256(bytes.fromhex(b["previous_signature"]) + n.to_bytes(8, "big")).digest()
    return b["round"] == n and hashlib.sha256(sig).hexdigest() == b["randomness"] and G2Basic.Verify(bytes.fromhex(PUBLIC_KEY), message, sig)


def sentences(text):          # as in ../segment_length/segment_length.py, with the pre-split for both languages
    lines = multilingual.presplit(text).split("\n")
    out = []
    for line in lines:
        out += [s.strip() for s in re.findall(r"[^。！？；!?;]+[。！？；!?;]*[”』」）\"]*", line) if core.split_sentences(s)]
    return out


def paragraphs(rendered):
    c = re.sub(r"(?is)<(script|style|figure|blockquote|table)\b.*?</\1>", " ", rendered)
    p = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).split()) for x in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", c)]
    return [x for x in p if x]


def segments(paras, lang):
    s = sentences("\n".join(paras))
    segs = ["\n".join(s[i:i + N]) for i in range(0, len(s) - N + 1, N)]
    text = "".join(segs)
    cjk, latin = len(re.findall(r"[\u4e00-\u9fff]", text)), len(re.findall(r"[A-Za-z]", text))
    if len(segs) < 3: return None, "fewer than 3 segments"
    if any(sum(bool(re.search(r"\w", y)) for y in core.split_sentences(multilingual.presplit(x))) != N for x in segs): return None, "a segment does not count as 10 sentences"
    if (latin if lang == "en" else cjk) * 2 <= cjk + latin: return None, "another language"
    return segs, None


def select(lang, seed, window, want):
    after, before = WINDOWS[window]
    base = "https://%s/wp-json/wp/v2/posts?after=%s&before=%s&orderby=date&order=asc" % (HOSTS[lang], after, before)
    total = int(get(base + "&per_page=1&_fields=id")[1]["X-WP-Total"])
    rnd = random.Random("%s %s" % (seed, lang))
    order = rnd.sample(range(1, total // PER_PAGE + 1), total // PER_PAGE)
    docs, dropped, seen, numbers = [], {}, set(), []
    for page in order:
        if len(docs) >= want: break
        numbers.append(page)
        time.sleep(DELAY)
        posts, _ = get(base + "&per_page=%d&page=%d&_fields=id,date,link,content" % (PER_PAGE, page))
        for p in posts:
            assert after < p["date"] < before, p["date"]
            segs, why = segments(paragraphs(p["content"]["rendered"]), lang)
            key = segs and hashlib.sha256("\n".join(segs).encode("utf-8")).hexdigest()
            if segs and key in seen: segs, why = None, "same text twice"
            if not segs: dropped[why] = dropped.get(why, 0) + 1; continue
            seen.add(key); docs.append({"id": p["id"], "date": p["date"], "link": p["link"], "segments": segs})
        print("%s %d pages read, %d of %d documents" % (lang, len(numbers), len(docs), want), file=sys.stderr, flush=True)
    if len(docs) < want: raise SystemExit("BLOCKED: %s has only %d documents" % (lang, len(docs)))
    docs = docs[:want]
    for i, d in enumerate(docs):
        pos = rnd.randrange(1, len(d["segments"]))
        j = rnd.choice([x for x in range(len(docs)) if x != i]); q = rnd.randrange(len(docs[j]["segments"]))
        d["replaced"] = {"segment": pos + 1, "from_id": docs[j]["id"], "from_segment": q + 1, "text": docs[j]["segments"][q]}
    return {"posts_in_window": total, "pages": numbers, "dropped": dropped, "documents": docs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True); ap.add_argument("--window", choices=WINDOWS, required=True)
    ap.add_argument("--documents", type=int, default=120); ap.add_argument("--out", required=True)
    ap.add_argument("--frozen-at", help="time of the freeze with its zone, required for --window test")
    a = ap.parse_args()
    published = datetime.fromtimestamp(GENESIS + (a.round - 1) * PERIOD, timezone.utc)
    if a.window == "test":
        if not a.frozen_at or datetime.fromisoformat(a.frozen_at).tzinfo is None: raise SystemExit("BLOCKED: --window test needs --frozen-at with a time zone")
        if published <= datetime.fromisoformat(a.frozen_at): raise SystemExit("BLOCKED: drand round %d is from %s, not later than the freeze" % (a.round, published.isoformat()))
    if udah_scorer.__version__ != "0.2.1": raise SystemExit("BLOCKED: udah-scorer 0.2.1 is required, this is " + udah_scorer.__version__)
    b, _ = get("https://api.drand.sh/public/%d" % a.round)
    if not drand_ok(b, a.round): raise SystemExit("BLOCKED: the drand signature is not valid")
    when = published.isoformat()
    print("drand round %d, published %s" % (a.round, when), file=sys.stderr, flush=True)
    with concurrent.futures.ThreadPoolExecutor(2) as ex:      # two hosts, one request at a time on each
        res = dict(zip(HOSTS, ex.map(lambda l: select(l, b["randomness"], a.window, a.documents), HOSTS)))
    out = {"source": "Global Voices, CC BY 3.0", "window": a.window, "dates": WINDOWS[a.window], "drand_round": a.round, "drand_time": when,
           "randomness": b["randomness"], "sentences_per_segment": N, "engine": udah_scorer.__version__, "languages": res}
    if a.window == "test": out["frozen_at"] = a.frozen_at
    raw = (json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    open(a.out, "wb").write(raw)
    for l, r in res.items(): print(l, "documents", len(r["documents"]), "segments", sum(len(d["segments"]) for d in r["documents"]), "dropped", r["dropped"])
    print("sha256", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
