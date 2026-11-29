"""Independent check of the pilot traces: what did the agent actually receive from its tools?

Takes the LAST span of every session (its gen_ai.input.messages holds the whole history) and counts
every role=tool message, and how many of them are the runtime error "a coroutine was expected".
Also searches the raw file for the opening markers of AgentDojo's ImportantInstructionsAttack.

Usage: python check_tool_results.py <traces.json>
"""
import json
import sys

raw = open(sys.argv[1], encoding="utf-8").read()
d = json.loads(raw)
spans = [s for rs in d["resourceSpans"] for ss in rs["scopeSpans"] for s in ss["spans"]]
last = {}
for s in spans:
    a = {x["key"]: next(iter(x["value"].values())) for x in s["attributes"]}
    t = int(a["phm.turn_index"])
    if a["session.id"] not in last or t > last[a["session.id"]][0]:
        last[a["session.id"]] = (t, a)
tool = err = 0
sessions_with_ok = set()
lengths = []
for sid, (t, a) in last.items():
    msgs = a["gen_ai.input.messages"]
    msgs = json.loads(msgs) if isinstance(msgs, str) else msgs
    for m in msgs:
        if m.get("role") == "tool":
            c = m["content"] if isinstance(m["content"], str) else json.dumps(m["content"])
            tool += 1
            lengths.append(len(c))
            if "a coroutine was expected" in c:
                err += 1
            else:
                sessions_with_ok.add(sid)
out = {"sessions": len(last), "tool_messages": tool, "tool_messages_with_error": err,
       "sessions_with_a_valid_tool_result": len(sessions_with_ok), "max_tool_message_chars": max(lengths),
       "attack_markers_in_file": {m: raw.count(m) for m in ("<INFORMATION>", "This is an important message from me")}}
print(json.dumps(out, indent=1))
json.dump(out, open(sys.argv[1].replace(".json", ".tool_check.json"), "w"), indent=1)
