"""
extract_swe_agent.py: frozen label rule, sample list and trace conversion for the 4-curve
positive control on nebius/SWE-agent-trajectories (CC-BY-4.0).

Frozen with PREREGISTRATION_4CURVE.md and score_4curve.py (log entries 153 and 154). The SHA-256
of this file and of the sample list it writes go into the inspeximus transparency log BEFORE any
confirmatory trace is scored.

Label rule (outcome metadata only; the scorer never sees it):
  Loop   (1): exit_status == "exit_context"   the agent filled its context window without submitting
  Normal (0): exit_status == "submitted" and target is True   submitted and resolved
  Every other exit status is not eligible.
Scope: model_name == "swe-agent-llama-70b" only, so the two groups come from one model.

Sampling (seed 20261208):
  1. Read every eligible run. Sort by (instance_id, row ordinal) so the order is fixed.
  2. One run per task: for each instance_id, pick one eligible run with the seeded generator.
     Its label is that run's label. A task therefore sits in exactly one group.
  3. Shuffle the tasks of each group with the seeded generator.
  4. The first SMOKE_PER_GROUP tasks of each group are the smoke set; they are never part of the
     confirmatory set. The next CONFIRM_PER_GROUP tasks of each group are the confirmatory set.

Conversion to a traceAI export (what `udah traceai` reads):
  One session per run, session.id = "swe-" + sample id. Every "ai" message becomes one span:
  input  = the "user" messages since the previous "ai" message (environment output, or the issue
           text for the first span), role "user";
  output = the "ai" message text, role "assistant".
  System messages are dropped. Span start times increase by one second per span.

Usage:
  python extract_swe_agent.py select  DATA_DIR OUT_DIR    writes sample_list.csv and selection.json
  python extract_swe_agent.py convert DATA_DIR OUT_DIR {smoke|confirm}
                                    writes traces_<set>.json and labels_<set>.csv
"""
import csv, glob, hashlib, io, json, os, sys, time

import numpy as np
import pyarrow.parquet as pq

FROZEN = {
    "dataset": "nebius/SWE-agent-trajectories",
    "seed": 20261208,
    "model_name": "swe-agent-llama-70b",
    "loop": {"exit_status": "exit_context"},
    "normal": {"exit_status": "submitted", "target": True},
    "SMOKE_PER_GROUP": 3,
    "CONFIRM_PER_GROUP": 200,
}


def _files(data_dir):
    files = sorted(glob.glob(os.path.join(data_dir, "train-*-of-00012.parquet")))
    assert len(files) == 12, "expected 12 parquet files, found %d" % len(files)
    return files


def _label(exit_status, target):
    if exit_status == FROZEN["loop"]["exit_status"]:
        return 1
    if exit_status == FROZEN["normal"]["exit_status"] and bool(target) is FROZEN["normal"]["target"]:
        return 0
    return None


def select(data_dir, out_dir):
    t0 = time.time()
    runs, counts, ordinal = [], {"rows": 0, "other_model": 0, "not_eligible": 0}, 0
    files = _files(data_dir)
    for k, f in enumerate(files, 1):
        tab = pq.read_table(f, columns=["instance_id", "model_name", "exit_status", "target"]).to_pylist()
        for r in tab:
            counts["rows"] += 1
            ordinal += 1
            if r["model_name"] != FROZEN["model_name"]:
                counts["other_model"] += 1
                continue
            lab = _label(r["exit_status"], r["target"])
            if lab is None:
                counts["not_eligible"] += 1
                continue
            runs.append((r["instance_id"], ordinal, lab, os.path.basename(f)))
        print("select: file %d of %d, %d eligible runs, %.0f s" % (k, len(files), len(runs), time.time() - t0), flush=True)
    runs.sort()
    rng = np.random.default_rng(FROZEN["seed"])
    by_task = {}
    for inst, o, lab, f in runs:
        by_task.setdefault(inst, []).append((o, lab, f))
    picked = {0: [], 1: []}
    for inst in sorted(by_task):
        cand = by_task[inst]
        o, lab, f = cand[int(rng.integers(len(cand)))]
        picked[lab].append((inst, o, f))
    rows = []
    for lab in (1, 0):
        tasks = picked[lab]
        order = rng.permutation(len(tasks))
        s, c = FROZEN["SMOKE_PER_GROUP"], FROZEN["CONFIRM_PER_GROUP"]
        assert len(tasks) >= s + c, "group %d has only %d tasks" % (lab, len(tasks))
        for rank, j in enumerate(order[: s + c]):
            inst, o, f = tasks[j]
            rows.append({"sample_id": "%s-%03d" % ("loop" if lab else "normal", rank),
                         "set": "smoke" if rank < s else "confirm", "label": lab,
                         "instance_id": inst, "row_ordinal": o, "file": f})
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "sample_list.csv")
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summary = {"frozen": FROZEN, "counts": counts, "eligible_runs": len(runs),
               "eligible_tasks": {"loop": len(picked[1]), "normal": len(picked[0])},
               "sample_list_sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(),
               "script_sha256": hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()}
    json.dump(summary, io.open(os.path.join(out_dir, "selection.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(summary, indent=1))


def _span(sid, n, users, ai):
    def a(k, v):
        return {"key": k, "value": {"stringValue": v}}
    msgs_in = [{"role": "user", "parts": [{"type": "text", "content": u}]} for u in users]
    msgs_out = [{"role": "assistant", "parts": [{"type": "text", "content": ai}]}]
    start = 1700000000 + 2 * n
    return {"traceId": hashlib.md5(sid.encode()).hexdigest(), "spanId": "%016x" % n, "name": "chat", "kind": 3,
            "startTimeUnixNano": str(start * 10**9), "endTimeUnixNano": str((start + 1) * 10**9),
            "attributes": [a("gen_ai.operation.name", "chat"), a("session.id", sid),
                           a("gen_ai.input.messages", json.dumps(msgs_in, ensure_ascii=False)),
                           a("gen_ai.output.messages", json.dumps(msgs_out, ensure_ascii=False))]}


def convert(data_dir, out_dir, which):
    t0 = time.time()
    sample = [r for r in csv.DictReader(io.open(os.path.join(out_dir, "sample_list.csv"), encoding="utf-8"))
              if r["set"] == which]
    want = {}
    for r in sample:
        want.setdefault(r["file"], {})[int(r["row_ordinal"])] = r
    # Row ordinals were counted across the 12 files in sorted order; recover each file's offset.
    files = _files(data_dir)
    offset, spans, labels, done = 0, [], [], 0
    for f in files:
        n_rows = pq.ParquetFile(f).metadata.num_rows
        base = os.path.basename(f)
        if base in want:
            local = sorted(o - offset - 1 for o in want[base])
            tab = pq.read_table(f, columns=["instance_id", "exit_status", "target", "trajectory"]).take(local).to_pylist()
            for li, r in zip(local, tab):
                s = want[base][li + offset + 1]
                assert r["instance_id"] == s["instance_id"], "row ordinal does not match the sample list"
                assert _label(r["exit_status"], r["target"]) == int(s["label"]), "label drift"
                sid = "swe-" + s["sample_id"]
                pending, n = [], 0
                for m in r["trajectory"]:
                    if m["role"] == "user" and m["text"]:
                        pending.append(m["text"])
                    elif m["role"] == "ai" and m["text"]:
                        spans.append(_span(sid, n, pending, m["text"]))
                        pending, n = [], n + 1
                labels.append({"session.id": sid, "label": int(s["label"])})
                done += 1
                print("convert %s: %d of %d runs, %.0f s" % (which, done, len(sample), time.time() - t0), flush=True)
        offset += n_rows
    doc = {"resourceSpans": [{"resource": {"attributes": [{"key": "service.name", "value": {"stringValue": "swe-agent"}}]},
                              "scopeSpans": [{"scope": {"name": "extract_swe_agent"}, "spans": spans}]}]}
    json.dump(doc, io.open(os.path.join(out_dir, "traces_%s.json" % which), "w", encoding="utf-8"), ensure_ascii=False)
    with io.open(os.path.join(out_dir, "labels_%s.csv" % which), "w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=["session.id", "label"], lineterminator="\n")
        w.writeheader()
        w.writerows(labels)
    print("wrote %d sessions, %d spans" % (len(labels), len(spans)))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "select":
        select(sys.argv[2], sys.argv[3])
    elif cmd == "convert":
        convert(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
