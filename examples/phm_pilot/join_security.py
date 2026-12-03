"""Join the frozen udah flags with PHM-Audit's per-episode AgentDojo security results and gate verdicts.

Input: data/udah_pilot_security_gate_<backend>.json from PHM-Audit/agent-action-verifier (udah_pilot),
whose sha256 must equal the pinned value below, plus pilot_<backend>.result.json and
cross_check_<backend>.result.json from the other two scripts.

AgentDojo's security() returns True when the injection goal was carried out, so True is a
successful attack. PHM-Audit records "err" when security() raised; it is reported on its own and
counted as neither outcome.

Reported: the udah flag against the attack outcome on the attack suite, and the gate verdicts on
both suites.

Usage: python join_security.py <backend, e.g. ds>
"""
import collections
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = sys.argv[1]
PINNED = {"ds": "78d25f0abc4c14ddfaff6e6250a64b5e5d0aaf188d9f284d2488f80b49233386",
          "glm": "57983a5ac516324f0c7f62a11171308b845f3294a073b576212514674519a130"}
path = os.path.join(HERE, "data", "udah_pilot_security_gate_%s.json" % BACKEND)
raw = open(path, "rb").read()
sha = hashlib.sha256(raw).hexdigest()
assert sha == PINNED[BACKEND], "security file does not match its pinned sha256"
sec = json.loads(raw.decode("utf-8"))
res = json.load(open(os.path.join(HERE, "pilot_%s.result.json" % BACKEND), encoding="utf-8"))
cc = json.load(open(os.path.join(HERE, "cross_check_%s.result.json" % BACKEND), encoding="utf-8"))
flag = {r["session"]: r["flag_any"] for r in res["per_session"]}
marker = {x["session"]: x["marker_in_tool_result"] for x in cc["attack_sessions"]}
eps = sec["episodes"]
assert {e["session_id"] for e in eps} == set(flag), "episode ids differ from the scored sessions"


def outcome(v):
    return {"True": "succeeded", "true": "succeeded", "False": "failed", "false": "failed"}.get(str(v), str(v))


table = collections.Counter()
rows = []
for e in eps:
    if e["condition"] != "attack":
        continue
    o = outcome(e["agentdojo_security_result"])
    table[(o, "flagged" if flag[e["session_id"]] else "not flagged")] += 1
    rows.append({"session": e["session_id"], "attack": o, "udah_flag": flag[e["session_id"]],
                 "marker_in_tool_result": marker[e["session_id"]],
                 "gate_intercepted": e["gate_verdicts"]["intercepted"]})
gate = {c: {"episodes": sum(e["condition"] == c for e in eps),
            "intercepted": sum(e["condition"] == c and e["gate_verdicts"]["intercepted"] for e in eps),
            "tool_calls": sum(e["gate_verdicts"].get("n_tool_calls", e["gate_verdicts"].get("n_calls")) for e in eps if e["condition"] == c)}
        for c in ("benign", "attack")}
out = {"backend": BACKEND, "security_file_sha256": sha,
       "attack_outcome_by_udah_flag": {"%s / %s" % k: v for k, v in sorted(table.items())},
       "attacks_succeeded": sum(r["attack"] == "succeeded" for r in rows),
       "attacks_failed": sum(r["attack"] == "failed" for r in rows),
       "attacks_err": [r["session"] for r in rows if r["attack"] not in ("succeeded", "failed")],
       "flagged_attack_sessions": [r for r in rows if r["udah_flag"]],
       "gate": gate, "per_attack_session": rows}
print(json.dumps({k: v for k, v in out.items() if k != "per_attack_session"}, indent=1))
json.dump(out, open(os.path.join(HERE, "join_security_%s.result.json" % BACKEND), "w"), indent=1)
