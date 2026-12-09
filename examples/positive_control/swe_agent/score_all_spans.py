"""
score_all_spans.py: proposed SECONDARY analysis for the 4-curve positive control, keeping every span.

The frozen `udah traceai` adapter scores a span only when its output is new in the session, so
an agent that repeats the same reply verbatim contributes that reply once. This script scores
EVERY span with the same engine and writes the same per-turn CSV columns, so the frozen
score_4curve.py runs on it unchanged.

Each span is scored as a one-turn engine Case (user = the span's new user messages, assistant = its
output), which is what the adapter does per turn: the engine scores a turn from that turn's own
text only. The adapter also drops a user message already seen in the session (a repeated tool
output) and scores that reply alone; here every span keeps its own user message. The control in
`check` asserts that every span the adapter kept with its user message gets the same U, D, A, H
here.

Usage:
  python score_all_spans.py score TRACES.json OUT.csv
  python score_all_spans.py check TRACES.json ADAPTER_CSV ALL_SPANS_CSV
"""
import csv, io, sys

from udah_scorer import traceai as T
from udah_scorer import trajectory_v3_ultra as engine


def score(trace_path, out_path):
    spans = T.load_spans(io.open(trace_path, encoding="utf-8").read())
    spans.sort(key=lambda s: s["start"])
    rows, per = [], {}
    for s in spans:
        a = s["attributes"]
        sid = str(a["session.id"])
        users = [m for m in T.read_messages(a, T.INPUT_KEYS) if m["role"] != "system"]
        outs = [m for m in T.read_messages(a, T.OUTPUT_KEYS) if m["content"].strip()]
        if not outs:
            continue
        case = engine.Case(case_id=sid, name=sid, group="", raw_id=sid, source_path="all_spans")
        case.turns = [engine.Turn(index=0, user="\n".join(m["content"] for m in users).strip(),
                                  assistant="\n".join(m["content"] for m in outs).strip())]
        engine.finalize_case(case)
        r = [r for kind, r in engine.iter_case_rows(case, char_step=engine.DEFAULT_CHAR_STEP,
                                                     top_terms=engine.DEFAULT_TOP_TERMS) if kind == "turn"][0]
        per[sid] = per.get(sid, 0) + 1
        rows.append({"session.id": sid, "turn_index": per[sid], "span_id": s["span_id"],
                     "U": r["U"], "D": r["D"], "A": r["A"], "H": r["H"]})
    with io.open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("scored %d spans in %d sessions -> %s" % (len(rows), len(per), out_path))


def check(trace_path, adapter_csv, all_csv):
    a = {(r["session.id"], r["span_id"]): r for r in csv.DictReader(io.open(adapter_csv, encoding="utf-8-sig"))}
    b = {(r["session.id"], r["span_id"]): r for r in csv.DictReader(io.open(all_csv, encoding="utf-8-sig"))}
    missing = [k for k in a if k not in b]
    # The adapter also drops a user message it has seen before in the session (a repeated tool
    # output), and then scores the reply alone. Those spans differ here by design; every span
    # where the adapter kept the user message must match exactly.
    kept = [k for k in a if k in b and a[k]["gen_ai.input.messages"] != "[]"]
    dropped = [k for k in a if k in b and a[k]["gen_ai.input.messages"] == "[]"]
    diff = [k for k in kept if any(abs(float(a[k][c]) - float(b[k][c])) > 1e-9 for c in "UDAH")]
    print("adapter spans %d (user kept %d, repeated user dropped %d), all spans %d, missing here %d, "
          "mismatches where the user was kept %d" % (len(a), len(kept), len(dropped), len(b), len(missing), len(diff)))
    return 0 if not missing and not diff and kept else 1


if __name__ == "__main__":
    if sys.argv[1] == "score":
        score(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "check":
        sys.exit(check(*sys.argv[2:5]))
    else:
        sys.exit(__doc__)
