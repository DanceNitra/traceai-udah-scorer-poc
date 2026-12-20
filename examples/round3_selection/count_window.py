"""How many posts of 2009 to 2013 give a usable document? Counts only: no text is printed or stored and no rule is run.
   python count_window.py"""
import concurrent.futures, random, time
import select_round3 as s
def count(lang, pages=25):
    a, b = s.WINDOWS["test"]; base = "https://%s/wp-json/wp/v2/posts?after=%s&before=%s&orderby=date&order=asc" % (s.HOSTS[lang], a, b)
    total = int(s.get(base + "&per_page=1&_fields=id")[1]["X-WP-Total"]); used = read = 0
    for p in random.Random("count " + lang).sample(range(1, total // 10 + 1), pages):
        time.sleep(s.DELAY)
        for x in s.get(base + "&per_page=10&page=%d&_fields=content" % p)[0]:
            read += 1; used += s.segments(s.paragraphs(x["content"]["rendered"]), lang)[0] is not None
    return "%s: posts in window %d, read %d, usable %d, expected in window %d" % (lang, total, read, used, total * used // read)
with concurrent.futures.ThreadPoolExecutor(2) as ex: print("\n".join(ex.map(count, s.HOSTS)))
