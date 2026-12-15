"""Fetch the clean policy prose used by segment_length.py and pin it by revision id.

    python fetch_corpus.py            fetches the revisions listed in corpus.json, or the current ones
"""
import hashlib, html, json, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = {
    "en": ["Wikipedia:Verifiability", "Wikipedia:Neutral point of view", "Wikipedia:No original research",
           "Wikipedia:Blocking policy", "Wikipedia:Deletion policy", "Wikipedia:Biographies of living persons"],
    "zh": ["Wikipedia:可供查证", "Wikipedia:中立的观点", "Wikipedia:非原创研究",
           "Wikipedia:封禁方针", "Wikipedia:删除方针", "Wikipedia:生者传记"],
}

def get(lang, title, revid):
    q = {"action": "parse", "prop": "text|revid", "format": "json", "formatversion": "2"}
    q.update({"oldid": revid} if revid else {"page": title, "redirects": "1"})
    if lang == "zh":
        q["variant"] = "zh-cn"
    url = "https://%s.wikipedia.org/w/api.php?%s" % (lang, urllib.parse.urlencode(q))
    req = urllib.request.Request(url, headers={"User-Agent": "segment-length-check/1.0"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())["parse"]

def prose(h):
    h = re.sub(r"<(style|script|table|sup)\b.*?</\1>", "", h, flags=re.S)
    out = []
    for p in re.findall(r"<p\b[^>]*>(.*?)</p>", h, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip()
        if len(t) >= 40 and t[-1] in ".!?。！？":
            out.append(t)
    return "\n".join(out) + "\n"

def main():
    path = os.path.join(HERE, "corpus.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    pinned = {(r["lang"], r["title"]): r for r in old}
    os.makedirs(os.path.join(HERE, "corpus"), exist_ok=True)
    rows, bad = [], 0
    for lang, titles in PAGES.items():
        for i, title in enumerate(titles):
            was = pinned.get((lang, title), {})
            d = get(lang, title, was.get("revid"))
            raw = prose(d["text"]).encode("utf-8")
            name = "%s_%d.txt" % (lang, i + 1)
            open(os.path.join(HERE, "corpus", name), "wb").write(raw)
            row = {"lang": lang, "title": title, "revid": d["revid"], "file": name,
                   "chars": len(raw.decode("utf-8")), "sha256": hashlib.sha256(raw).hexdigest()}
            bad += bool(was) and was["sha256"] != row["sha256"]
            rows.append(row)
            print(name, row["revid"], row["chars"], flush=True)
            time.sleep(1)
    if not old:
        open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    print("pages that differ from corpus.json:", bad)
    return 1 if bad else 0

sys.exit(main())
