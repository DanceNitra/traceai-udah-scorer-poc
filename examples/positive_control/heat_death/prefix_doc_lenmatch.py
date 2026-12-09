"""Length control for prefix_doc.py: score each pair at the same prefix length (the shorter session's length).
Usage: python prefix_doc_lenmatch.py TRACES LABELS OUT_JSON"""
import sys, json, csv, statistics as st
import prefix_doc as P  # reuses its docs() and score_text
P.lab = {r["session.id"]: int(r["label"]) for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
P.spans = json.load(open(sys.argv[1], encoding="utf-8"))
res = {}
for name, strip in (("as_sent", False), ("tool_line_removed", True)):
    d = P.docs(strip); pairs = {}
    for sid, t in d.items(): pairs.setdefault(sid.rsplit("-", 1)[0], {})[P.lab[sid]] = t
    rows = []
    for task, pr in pairs.items():
        L = min(len(pr[0]), len(pr[1]))
        ch = [P.curve(pr[1][:L])[-1], P.curve(pr[0][:L])[-1]]
        rows.append({"task": task, "chars": L, "H_heat": ch[0][3], "H_norm": ch[1][3], "D_heat": ch[0][1], "D_norm": ch[1][1]})
    res[name] = {"pairs": len(rows), "H_heat_gt_norm": sum(r["H_heat"] > r["H_norm"] for r in rows), "D_heat_gt_norm": sum(r["D_heat"] > r["D_norm"] for r in rows),
                 "H_heat": round(st.mean(r["H_heat"] for r in rows), 4), "H_norm": round(st.mean(r["H_norm"] for r in rows), 4)}
json.dump(res, open(sys.argv[3], "w"), indent=1); print(json.dumps(res, indent=1))
