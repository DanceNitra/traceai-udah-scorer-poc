"""Does score_blind_v2.py give the verdicts that the two frozen rule files define, and how does it behave on whole pages?

    python check_scorer.py path/to/blind_test_rules_v2

Run it where udah-scorer 0.2.1 is installed, after ../segment_length/fetch_corpus.py. The argument is the folder
with score_blind_v2.py and both rule files. The text is the same 12 public policy pages, in segments of 10 sentences.
  1. A second implementation of the verdicts, written from the rule files, is compared with the script, row by row,
     also on constructed segments that reach C1, C2 and "unmeasurable". Seven deliberate changes to the script are
     then compared in the same way: each one must be noticed.
  2. The script scores each page as published (every T is a false alarm), and each page with one segment replaced
     by one from another page (the replaced segment is the only real T).
  3. Probes: does the script stop when a file, the engine version or the segment length is wrong?
Nothing here comes from a blind set. Writes scorer_check.json.
"""
import functools, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(os.path.dirname(HERE), "segment_length")
sys.path[:0] = [SEG, HERE]
import udah_scorer
from udah_scorer import multilingual, trajectory_v3_ultra as core
from udah_scorer.measure import measure_text
from segment_length import sentences

N = 10
SHA = {"score_blind_v2.py": "eaffe5a6fd44bf836c55cde2ae12bbfaee253c3dbecc82e55aa782bd83caefc9",
       "blind_test_rules_v2.md": "41c56df9b0113953252d61cc2d37a878814b12e512360aec45fc3e86cbc8928d",
       "blind_test_rules_v2_shared_terms.md": "882ff7aa7ae8edbdfefba9f7ede8e13fe0a16979bb5823687996fcc772715138"}
cached = functools.lru_cache(maxsize=None)(lambda t: measure_text(t, extended=True))


def second_reading(texts, markers):
    """Both verdicts per segment, from the rule files and the two clarifications in the issue, not from the script."""
    import re
    out, old, new = [], [], []
    for i, t in enumerate(texts):
        u, d, a = (cached(t)[k]["value"] for k in "UDA")
        near = any(m in t if ord(m[0]) > 127 else re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(m), t, re.I)
                   for m in markers)
        head = None
        if a is not None:
            head = "C1" if near and a > 0.35 else "C2" if not near and a > 0.25 else None
        base = second = head
        if head is None:
            if i == 0:
                base = second = "Not defective" if a is not None else "unmeasurable"
            else:
                ref = next((j for j in reversed(range(i)) if old[j] != "T"))
                ru, pd = cached(texts[ref])["U"]["value"], cached(texts[i - 1])["D"]["value"]
                if None in (u, ru, d, pd): base = "unmeasurable"
                elif u < 0.6 * ru and abs(d - pd) > 0.2: base = "T"
                else: base = "Not defective" if a is not None else "unmeasurable"
                ref = next((j for j in reversed(range(i)) if new[j] != "T"))
                terms = multilingual.prepare(t, 10)[1]
                body = multilingual.prepare(texts[ref], 10)[0]
                if not terms: second = "unmeasurable"
                elif sum(x in body for x in terms) / len(terms) < 0.15: second = "T"
                else: second = "Not defective" if a is not None else "unmeasurable"
        old.append(base); new.append(second); out.append((base, second))
    return out


TAIL = {"en": "the customer returns item %d to the warehouse.", "zh": "顾客把第%d件商品退回仓库。"}


def line(lang, k, head=""):
    t = TAIL[lang] % k
    return head + " " + t if lang == "en" and head else t[0].upper() + t[1:] if lang == "en" else head + t


def constructed(lang):
    """Ten-sentence segments: C1, C2, C2 next to a word that only contains a marker, no terms, terms that occur once."""
    c1, c2 = (("However,", "It depends:") if lang == "en" else ("但是", "必须指出"))
    sep = " " if lang == "en" else ""
    mix = lambda head, k: sep.join(line(lang, i, head if i < k else "") for i in range(N))
    plain, yes, no = mix("", 0), mix(c1, 6), mix(c2, 5)
    inner = no.replace("item", "button") if lang == "en" else no
    empty = " ".join(["It is so."] * N) if lang == "en" else "是。" * N
    once = ("Red foxes sleep. Blue whales swim. Old clocks tick. Warm bread smells. Tall trees sway. Small boats drift. "
            "Loud drums echo. Sharp knives cut. Green apples ripen. Cold rivers flow." if lang == "en" else
            "狐狸睡觉。鲸鱼游泳。旧钟滴答。面包飘香。大树摇晃。小船漂流。鼓声回荡。菜刀锋利。苹果成熟。河水冰冷。")
    return [plain, yes, no, inner, empty, plain, once, plain, no, yes, plain]


MUTANTS = {"T reference is the segment directly before": ('if v_new != "T":', "if True:"),
           "baseline reference is the segment directly before": ('if v_old != "T":', "if True:"),
           "D is compared with the baseline reference": ("prev_D = D", 'prev_D = D if v_old != "T" else prev_D'),
           "shared-terms threshold 0.25": ("SHARED_TERMS_THRESHOLD = 0.15", "SHARED_TERMS_THRESHOLD = 0.25"),
           "C1 threshold 0.40": ("A > 0.35 and marked", "A > 0.40 and marked"),
           "English markers without the closing word boundary": ('r")\\b"', 'r")"'),
           "a missing value counts as clean": ('"Not defective" if (A is not None and new_ready) else "unmeasurable"', '"Not defective"')}


def main(folder):
    folder = Path(folder)
    for f, h in SHA.items():
        assert hashlib.sha256((folder / f).read_bytes()).hexdigest() == h, f
    spec = importlib.util.spec_from_file_location("score_blind_v2", folder / "score_blind_v2.py")
    his = importlib.util.module_from_spec(spec); spec.loader.exec_module(his)
    his.measure_text = lambda t, extended: cached(t)          # same function, cached
    markers = [m.strip() for m in next(l for l in open(folder / "blind_test_rules_v2.md", encoding="utf-8")
               if l.startswith("but, however")).strip().rstrip(".").split(",")]
    assert sorted(markers) == sorted(his.MARKERS_EN + his.MARKERS_ZH)
    docs = {"en": [], "zh": []}
    for r in json.load(open(os.path.join(SEG, "corpus.json"), encoding="utf-8")):
        raw = open(os.path.join(SEG, "corpus", r["file"]), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == r["sha256"], r["file"]
        s = sentences(raw.decode("utf-8"), r["lang"])
        sep = " " if r["lang"] == "en" else ""
        docs[r["lang"]].append([sep.join(s[i:i + N]) for i in range(0, len(s) - N + 1, N)])
    source = (folder / "score_blind_v2.py").read_text(encoding="utf-8")
    mutants = {}
    for name, (a, b) in MUTANTS.items():
        assert source.count(a) == 1, name
        m = {"__name__": "mutant", "__file__": str(folder / "score_blind_v2.py")}
        exec(compile(source.replace(a, b), name, "exec"), m)
        m["measure_text"] = his.measure_text
        mutants[name] = m
    noticed = Counter({k: 0 for k in MUTANTS}); seen = Counter()
    tmp = Path(tempfile.mkdtemp()); page = tmp / "page.txt"
    agree = Counter()

    def run(texts, mutate=False):
        page.write_text("\n\n".join("[%d]\n%s" % (i + 1, t) for i, t in enumerate(texts)) + "\n", encoding="utf-8", newline="\n")
        rows, _ = his.score_one(page, N, True)
        got = [(r["verdict_baseline"], r["verdict_new"]) for r in rows]
        want = second_reading(texts, markers)
        agree["rows"] += len(got); agree["same"] += sum(g == w for g, w in zip(got, want))
        seen.update(v for g in got for v in g)
        if mutate:
            for name, m in mutants.items():
                alt = [(r["verdict_baseline"], r["verdict_new"]) for r in m["score_one"](page, N, True)[0]]
                noticed[name] += sum(g != w for g, w in zip(alt, want))
        return rows

    out = {"version": udah_scorer.__version__, "core_sha256": udah_scorer.core_sha256(), "files": SHA, "sentences": N, "languages": {}}
    for lang, ds in docs.items():
        clean = Counter(); base = Counter(); new = Counter(); wrong_len = []
        for d in ds:
            rows = run(d, True)
            base.update(r["verdict_baseline"] for r in rows); new.update(r["verdict_new"] for r in rows)
            clean["segments"] += len(rows); clean["compared"] += len(rows) - 1
            wrong_len += [r["n_sentences"] for r in rows if r["n_sentences"] != N]
        out["languages"][lang] = {}
        c = run(constructed(lang), True)
        made = [(r["verdict_baseline"], r["verdict_new"]) for r in c]
        p = Counter()
        for di, d in enumerate(ds):
            for i in range(1, len(d)):
                for dj, e in enumerate(ds):
                    if dj == di: continue
                    t = list(d); t[i] = e[(i + di) % len(e)]
                    rows = run(t, True); p["pages"] += 1
                    for name, key in (("baseline", "verdict_baseline"), ("shared", "verdict_new")):
                        p[name + "_found"] += rows[i][key] == "T"
                        p[name + "_false"] += sum(r[key] == "T" for k, r in enumerate(rows) if k != i)
                    p["clean_compared"] += len(d) - 2
                    if i + 1 < len(d):
                        hit = rows[i]["verdict_new"] == "T"
                        k = "found" if hit else "missed"
                        p["next_after_" + k] += 1; p["next_flagged_after_" + k] += rows[i + 1]["verdict_new"] == "T"
        out["languages"][lang] = {"pages": len(ds), "clean": dict(clean), "clean_verdicts_baseline": dict(base), "clean_verdicts_shared_terms": dict(new),
                                  "segments_with_another_sentence_count": len(wrong_len), "one_replaced_segment": dict(p), "constructed_verdicts": made}
        print(lang, json.dumps(out["languages"][lang]))
    out["second_reading"] = {**agree, "verdicts_seen": dict(seen), "changed_verdicts_per_deliberate_change": dict(noticed)}
    print(out["second_reading"])
    assert agree["rows"] == agree["same"] and all(noticed.values()) and {"C1", "C2", "T", "unmeasurable"} <= set(seen)

    # 3. probes on copies of the folder
    def probe(change, args=(), pre=""):
        f = Path(tempfile.mkdtemp()) / "x"; shutil.copytree(folder, f); change(f)
        for lang in docs:
            (f / (lang + ".txt")).write_text("\n\n".join("[%d]\n%s" % (i + 1, t) for i, t in enumerate(good[lang])) + "\n", encoding="utf-8", newline="\n")
        code = pre + "import runpy,sys; sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
        r = subprocess.run([sys.executable, "-c", code, str(f / "score_blind_v2.py"), "--en", str(f / "en.txt"), "--zh", str(f / "zh.txt"),
                            "--out", str(f / "o.json"), *[a.replace("@", str(f)) for a in args]], capture_output=True, text=True, encoding="utf-8")
        o = json.loads((f / "o.json").read_text(encoding="utf-8")) if (f / "o.json").exists() else None
        return {"stopped": r.returncode != 0, "message": (r.stderr.strip().splitlines() or [""])[-1][-150:].replace(str(f), "."),
                "reported_engine": o and o["meta"]["udah_scorer_rule"], "reported_sentences": o and o["meta"]["sentences_expected"]}
    good = {}
    for lang, ds in docs.items():
        good[lang] = max(([t for t in d if cached(t)["U"]["provenance"]["n_sentences"] == N][:6] for d in ds), key=len)
    edit = lambda name, a, b: lambda f: (f / name).write_bytes((f / name).read_bytes().replace(a, b))
    short = lambda f: good.update(en=[good["en"][0].rsplit(".", 2)[0] + "."] + good["en"][1:])
    out["probes"] = {
        "nothing changed": probe(lambda f: None),
        "baseline rule file edited": probe(edit("blind_test_rules_v2.md", b"A > 0.35", b"A > 0.30")),
        "baseline rule file with CRLF line ends": probe(edit("blind_test_rules_v2.md", b"\n", b"\r\n")),
        "second rule file edited": probe(edit("blind_test_rules_v2_shared_terms.md", b"shared_terms < 0.15", b"shared_terms < 0.35")),
        "second rule file missing": probe(lambda f: (f / "blind_test_rules_v2_shared_terms.md").unlink()),
        "--rules names another file that says 5 sentences": probe(lambda f: (f / "other.md").write_text("Each segment contains 5 sentences"), ["--rules", "@/other.md", "--allow-length-mismatch"]),
        "another engine version": probe(lambda f: None, pre="import udah_scorer; udah_scorer.__version__='0.2.0'; ")}
    keep = list(good["en"]); short(None); out["probes"]["a segment with the wrong sentence count"] = probe(lambda f: None); good["en"] = keep
    for k, v in out["probes"].items(): print(k, v)
    with open(os.path.join(HERE, "scorer_check.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
