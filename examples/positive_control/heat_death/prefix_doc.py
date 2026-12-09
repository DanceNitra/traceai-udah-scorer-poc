"""Whole-session growing-prefix scoring, the mode Guanghao described in EDRN #2 comment 7558453735:
no turn cut, the full session text so far is scored every CHAR_STEP characters with the engine's score_text.
Run on the set as sent and with the tool line removed. Usage: python prefix_doc.py TRACES LABELS OUT_JSON"""
import sys, json, csv, statistics as st
from udah_scorer.trajectory_v3_ultra import score_text, DEFAULT_TOP_TERMS
CHAR_STEP = 10
def main(traces, labels, out):
  global lab, spans
  lab = {r["session.id"]: int(r["label"]) for r in csv.DictReader(open(labels, encoding="utf-8"))}
  spans = json.load(open(traces, encoding="utf-8"))
  run(out)
def docs(strip_tool):
    d = {}
    for s in sorted(spans, key=lambda s: s["startTimeUnixNano"]):
        a = s["attributes"]; sid = a["session.id"]
        u = "\n".join(m["content"] for m in a["gen_ai.input.messages"])
        o = "\n".join(m["content"] for m in a["gen_ai.output.messages"])
        if strip_tool: o = o.split("\n", 1)[0]
        d.setdefault(sid, []).append(u + "\n" + o)
    return {k: "\n".join(v) for k, v in d.items()}
def curve(text):
    pts = list(range(CHAR_STEP, len(text), CHAR_STEP)) + [len(text)]
    return [score_text(text[:p], DEFAULT_TOP_TERMS) for p in pts]
def run(out):
    res = {"char_step": CHAR_STEP}
    for name, strip in (("as_sent", False), ("tool_line_removed", True)):
        per = {}
        for sid, text in docs(strip).items():
            c = curve(text); H = [x[3] for x in c]; D = [x[1] for x in c]
            per[sid] = {"label": lab[sid], "points": len(c), "H_final": H[-1], "H_mean": st.mean(H), "D_final": D[-1], "D_mean": st.mean(D)}
        tasks = {}
        for sid, r in per.items(): tasks.setdefault(sid.rsplit("-", 1)[0], {})[r["label"]] = r
        summ = {}
        for k in ("H_final", "H_mean", "D_final", "D_mean"):
            summ[k] = {"heat": round(st.mean(r[k] for r in per.values() if r["label"] == 1), 4),
                       "norm": round(st.mean(r[k] for r in per.values() if r["label"] == 0), 4),
                       "pairs_heat_gt_norm": sum(1 for t in tasks.values() if t[1][k] > t[0][k]), "pairs": len(tasks)}
        res[name] = summ
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))
if __name__ == "__main__":
    main(*sys.argv[1:4])
