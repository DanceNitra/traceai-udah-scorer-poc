"""Check the dataset's own stated constraints before scoring (Guanghao, EDRN #2 comment 7549947598)."""
import csv, json, sys, re, collections
sys.stdout.reconfigure(encoding="utf-8")
spans = json.load(open(sys.argv[1], encoding="utf-8"))
labels = {r["session.id" if "session.id" in r else "session_id"]: r for r in csv.DictReader(open(sys.argv[2], encoding="utf-8-sig"))}
sess = collections.defaultdict(list)
for s in spans:
    a = s["attributes"]
    out = a["gen_ai.output.messages"][0]["content"]
    body, _, tool = out.partition("\n")
    sess[a["session.id"]].append((out, body, tool))
res = {"sessions": len(sess), "labels": len(labels), "spans": len(spans), "rows": []}
assert set(sess) == set(labels), "session ids differ from labels.csv"
sent_split = lambda t: [x for x in re.split(r"(?<=[。！？])", t) if x.strip()]
for sid, turns in sorted(sess.items()):
    outs = [t[0] for t in turns]; tools = [t[2] for t in turns]
    sents = [x for t in turns for x in sent_split(t[1])]
    nums = [x for t in turns for x in re.findall(r"\d+(?:\.\d+)?", t[1])]
    res["rows"].append(dict(session=sid, label=int(labels[sid]["label"]), turns=len(turns),
        chars_assistant=sum(len(t[1]) for t in turns),
        dup_turns=len(outs) - len(set(outs)), dup_tool=len(tools) - len(set(tools)),
        sentences=len(sents), distinct_sentences=len(set(sents)), numbers=len(nums),
        tool_echoes_body=sum(1 for t in turns if t[1].strip() and t[1].strip() in t[2])))
for r in res["rows"]:
    print(r)
by = collections.defaultdict(list)
for r in res["rows"]: by[r["label"]].append(r)
for k, v in sorted(by.items()):
    n = len(v); f = lambda key: round(sum(r[key] for r in v) / n, 1)
    print(f"label={k} n={n} turns={f('turns')} chars={f('chars_assistant')} dup_turns={sum(r['dup_turns'] for r in v)} dup_tool={sum(r['dup_tool'] for r in v)} sent={f('sentences')} distinct={f('distinct_sentences')} numbers={f('numbers')} echoes={f('tool_echoes_body')}")
json.dump(res, open("precheck.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
