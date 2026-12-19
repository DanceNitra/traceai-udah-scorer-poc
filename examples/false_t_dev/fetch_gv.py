"""Development sample from Global Voices (CC BY 3.0): posts published before 2016 only, so later posts stay untouched."""
import html, json, re, time, urllib.request
out = {}
for lang, host in (("en", "globalvoices.org"), ("zh", "zhs.globalvoices.org")):
    rows = []
    for page in range(1, 5):
        u = "https://%s/wp-json/wp/v2/posts?per_page=50&page=%d&before=2016-01-01T00:00:00&_fields=id,date,link,title,content" % (host, page)
        for k in range(3):
            try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "corpus-check"}), timeout=60)); break
            except Exception as e: print(lang, page, e, flush=True); d = []; time.sleep(10)
        for p in d:
            c = re.sub(r"(?is)<(script|style|figure|blockquote|table)\b.*?</\1>", " ", p["content"]["rendered"])
            paras = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).split()) for x in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", c)]
            rows.append({"id": p["id"], "date": p["date"], "link": p["link"], "title": html.unescape(p["title"]["rendered"]), "paragraphs": [x for x in paras if x]})
        print(lang, page, len(rows), flush=True); time.sleep(10)
    out[lang] = rows
json.dump(out, open("gv_dev.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
