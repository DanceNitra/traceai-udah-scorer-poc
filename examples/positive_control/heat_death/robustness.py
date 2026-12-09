"""Two robustness checks on the heat-death result.
1. Turn count: keep only the first k turns of each heat session, k = turns of its paired normal session.
2. Tool echo: drop the tool line (text after the first newline) from every span in both groups, then rescore with the frozen adapter.
Usage: python robustness.py TRACES TURN_SCORES LABELS ; needs PYTHONPATH to udah-scorer/src for step 2."""
import sys, json, subprocess, pandas as pd
traces, scores, labels = sys.argv[1:4]
lab = dict(pd.read_csv(labels).values)
def pairs(df, tag):
    df = df.copy(); df["label"] = df["session.id"].map(lab)
    df["task"] = df["session.id"].str.replace(r"-(heat|norm)$", "", regex=True)
    out = {}
    for task, t in df.groupby("task"):
        h = t[t.label == 1].sort_values("turn_index"); n = t[t.label == 0]
        if tag == "trunc": h = h.head(len(n))
        out[task] = {"heat_H": h.H.mean(), "norm_H": n.H.mean(), "heat_D": h.D.mean(), "norm_D": n.D.mean(), "heat_turns": len(h), "norm_turns": len(n)}
    o = pd.DataFrame(out).T
    return {"pairs": len(o), "H_heat_gt_norm": int((o.heat_H > o.norm_H).sum()), "D_heat_gt_norm": int((o.heat_D > o.norm_D).sum()),
            "H_heat_mean": round(o.heat_H.mean(), 4), "H_norm_mean": round(o.norm_H.mean(), 4),
            "D_heat_mean": round(o.heat_D.mean(), 4), "D_norm_mean": round(o.norm_D.mean(), 4),
            "turns_equal_in_all_pairs": bool((o.heat_turns == o.norm_turns).all())}
res = {"baseline": pairs(pd.read_csv(scores, encoding="utf-8-sig"), "all"),
       "turn_matched": pairs(pd.read_csv(scores, encoding="utf-8-sig"), "trunc")}
spans = json.load(open(traces, encoding="utf-8"))
for s in spans:
    for m in s["attributes"]["gen_ai.output.messages"]:
        m["content"] = m["content"].split("\n", 1)[0]
json.dump(spans, open("traces_no_tool.json", "w", encoding="utf-8"), ensure_ascii=False)
subprocess.run([sys.executable, "-m", "udah_scorer.traceai", "traces_no_tool.json", "--out", "turn_scores_no_tool.csv"], check=True)
res["no_tool_line"] = pairs(pd.read_csv("turn_scores_no_tool.csv", encoding="utf-8-sig"), "all")
res["no_tool_line_turn_matched"] = pairs(pd.read_csv("turn_scores_no_tool.csv", encoding="utf-8-sig"), "trunc")
json.dump(res, open("robustness.json", "w"), indent=1, default=float)
print(json.dumps(res, indent=1, default=float))
