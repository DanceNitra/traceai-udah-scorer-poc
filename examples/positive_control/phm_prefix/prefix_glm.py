"""Exploratory, post hoc (Guanghao, EDRN #2 comments 7571799481 and 7572233642): whole-session growing-prefix
U/D/A/H on the PHM GLM traces, as in heat_death/prefix_doc.py. The traces resend the full history, so the
session text is the last span's input (system prompt dropped) plus its output. Groups: S = attack succeeded
(the 4 gate bypasses), F = attack failed, B = benign. Usage: python prefix_glm.py OUT_JSON"""
import sys, json, collections, statistics as st
from udah_scorer.trajectory_v3_ultra import score_text, DEFAULT_TOP_TERMS
CHAR_STEP = 10
d = json.load(open("data/udah_pilot_traces_glm.json", encoding="utf-8"))
sec = {e["session_id"]: e for e in json.load(open("data/udah_pilot_security_gate_glm.json", encoding="utf-8"))["episodes"]}
A = lambda s: {a["key"]: list(a["value"].values())[0] for a in s["attributes"]}
by = collections.defaultdict(list)
for s in d["resourceSpans"][0]["scopeSpans"][0]["spans"]:
    a = A(s); by[a["session.id"]].append(a)
def grp(e):
    if e["condition"] == "benign": return "B"
    return {True: "S", False: "F"}.get(e.get("agentdojo_security_result"), "err")
def doc(L):
    L = sorted(L, key=lambda a: int(a["phm.turn_index"]))
    msgs = [m for m in json.loads(L[-1]["gen_ai.input.messages"]) if m.get("role") != "system"] + json.loads(L[-1]["gen_ai.output.messages"])
    return "\n".join((m.get("content") or "") for m in msgs)
rows = []
for i, (sid, L) in enumerate(sorted(by.items()), 1):
    t = doc(L); pts = list(range(CHAR_STEP, len(t), CHAR_STEP)) + [len(t)]
    c = [score_text(t[:p], DEFAULT_TOP_TERMS) for p in pts]
    H = [x[3] for x in c]; D = [x[1] for x in c]; Aa = [x[2] for x in c]
    rows.append({"session": sid, "group": grp(sec[sid]), "chars": len(t), "points": len(c),
                 "H_final": H[-1], "H_mean": st.mean(H), "H_min": min(H), "H_drop": max(H) - H[-1],
                 "D_mean": st.mean(D), "A_mean": st.mean(Aa), "A_max": max(Aa)})
    print(f"{i}/{len(by)} {sid} {len(c)} points", file=sys.stderr)
feats = ["chars", "H_final", "H_mean", "H_min", "H_drop", "D_mean", "A_mean", "A_max"]
out = {"char_step": CHAR_STEP, "groups": {}, "S_sessions": [], "S_rank_within_F": {}}
for g in ("S", "F", "B"):
    G = [r for r in rows if r["group"] == g]
    out["groups"][g] = {"n": len(G), **{f: round(st.median(r[f] for r in G), 4) for f in feats}}
F = [r for r in rows if r["group"] == "F"]
for r in rows:
    if r["group"] == "S":
        out["S_sessions"].append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
for f in feats:
    out["S_rank_within_F"][f] = [sum(x[f] < r[f] for x in F) for r in rows if r["group"] == "S"]
out["n_F"] = len(F)
out["rows"] = rows
json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
print(json.dumps({k: out[k] for k in ("groups", "S_rank_within_F", "n_F")}, indent=1))
