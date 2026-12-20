"""What does pull request 12 (udah-scorer 0.2.2) change in the scores and in the frozen verdicts?

    python review_pr12.py score SCORE_BLIND_V2 v021.json      # with udah-scorer 0.2.1 installed
    python review_pr12.py score SCORE_BLIND_V2 v022.json      # with the branch of the pull request
    python review_pr12.py compare v021.json v022.json         # writes engine_compare.json

SCORE_BLIND_V2 is the unchanged script. The text is the development text of ../false_t_dev (run its two scripts first)
and blind set 2, in segments of 10 sentences. Nothing from posts of 2009 to 2013 is read.
"""
import importlib.util, json, re, statistics, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBES = {"p.m. ends a sentence": "The museum closes at 5 p.m. The shop stays open.", "U.S. ends a sentence": "He moved to the U.S. The family followed.",
          "Inc. ends a sentence": "She works at Acme Inc. The office is in Nitra.", "U.S. inside a sentence": "The U.S. economy grew. Prices fell.",
          "no. ends a sentence": "The answer is no. The rule stays.", "No. 5": "See No. 5 for details. Then stop."}


def score(script, out):
    sys.path.insert(0, str(HERE.parent / "false_t_dev"))
    import udah_scorer, false_t
    from udah_scorer import multilingual, trajectory_v3_ultra as core
    spec = importlib.util.spec_from_file_location("sb", script); sb = importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)
    docs = {" ".join(k): v for k, v in false_t.load().items()}
    for l in ("en", "zh"):
        t = (HERE.parent / "blind_set_2" / ("blind_%s.txt" % l)).read_text(encoding="utf-8").strip()
        docs["blind set 2 " + l] = [[p.split("\n", 1)[1].strip() for p in t.split("\n\n")]]
    page, rows = Path(tempfile.mkdtemp()) / "page.txt", {}
    for k, ds in docs.items():
        for d in ds:
            page.write_text("\n\n".join("[%d]\n%s" % (i + 1, t) for i, t in enumerate(d)) + "\n", encoding="utf-8", newline="\n")
            for t, r in zip(d, sb.score_one(page, 10, True)[0]):
                rows.setdefault(k, []).append({"U": r["U"], "D": r["D"], "A": r["A"], "baseline": r["verdict_baseline"], "shared": r["verdict_new"],
                                               "core": list(core.score_text(t)), "latin": bool(re.search("[A-Za-z]", t))})
    json.dump({"version": udah_scorer.__version__, "rows": rows, "splits": {k: multilingual.presplit(v).split("\n") for k, v in PROBES.items()}},
              open(out, "w", encoding="utf-8"), ensure_ascii=False)


def compare(a, b):
    a, b = (json.load(open(p, encoding="utf-8")) for p in (a, b))
    out = {"versions": [a["version"], b["version"]], "text": {}, "splits": {k: [a["splits"][k], b["splits"][k]] for k in PROBES}}
    for k, A in a["rows"].items():
        B = b["rows"][k]; assert len(A) == len(B)
        o = out["text"][k] = {"segments": len(A)}
        for f in ("U", "D", "A", "core", "baseline", "shared"): o[f + "_changed"] = sum(x[f] != y[f] for x, y in zip(A, B))
        o["median_U"] = [round(statistics.median(r["U"] for r in X if r["U"] is not None), 3) for X in (A, B)]
        o["without_latin_letters"] = sum(not x["latin"] for x in A)
        o["scores_changed_without_latin_letters"] = sum(not x["latin"] and any(x[f] != y[f] for f in ("U", "D", "A", "core")) for x, y in zip(A, B))
        print(k, o)
    out["all"] = {f: sum(o[f] for o in out["text"].values()) for f in ("segments", "U_changed", "D_changed", "A_changed", "baseline_changed", "shared_changed",
                                                                   "without_latin_letters", "scores_changed_without_latin_letters")}
    print("all", out["all"])
    for k, v in out["splits"].items(): print(k, v)
    (HERE / "engine_compare.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


score(*sys.argv[2:]) if sys.argv[1] == "score" else compare(*sys.argv[2:])
