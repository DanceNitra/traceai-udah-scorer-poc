"""Third pre-registered analysis (EDRN #2, agreed in comment 7570675482): whole-session growing prefix.

No turn cut. Each session becomes one text: the messages in time order, system prompts dropped. When a
span resends the history, only the new tail is appended: its input must start with the transcript so far,
or with a suffix of it (a truncated history). Nothing else is removed, so repeated content stays in.
Every CHAR_STEP characters the text so far is scored with the engine's score_text. The output CSV has one
row per sample point, in the column layout `udah traceai` writes, so the frozen score_4curve.py reads it
unchanged; its `n_turns` then counts sample points, a length measure in units of CHAR_STEP characters.

Usage: python prefix_session.py TRACES OUT_CSV [--char-step N]
"""
import argparse, csv, io, sys, time
from concurrent.futures import ProcessPoolExecutor
from udah_scorer import traceai as T
from udah_scorer.trajectory_v3_ultra import score_text, DEFAULT_TOP_TERMS

CHAR_STEP = 500   # frozen before scoring: a 100k-character SWE-agent run gives 200 points; 10 would take days
WORKERS = 4       # shared machine: at most 4 processes


def new_tail(seen, incoming):
    if incoming[:len(seen)] == seen:
        return incoming[len(seen):]
    for start in range(1, len(seen)):
        tail = seen[start:]
        if incoming[:len(tail)] == tail:
            return incoming[len(tail):]
    return incoming


def session_texts(spans):
    chat = []
    for s in spans:
        inp = [m for m in T.read_messages(s["attributes"], T.INPUT_KEYS) if m["role"] != "system"]
        out = [m for m in T.read_messages(s["attributes"], T.OUTPUT_KEYS) if m["content"].strip()]
        chat.append((s, inp, out))
    chat.sort(key=lambda t: (t[0]["start"], t[0]["span_id"]))
    msgs, fps = {}, {}
    for span, inp, out in chat:
        sid = next((str(span["attributes"][k]) for k in T.SESSION_KEYS if span["attributes"].get(k)), None) \
            or "trace:" + span["trace_id"]
        seen = fps.setdefault(sid, []); text = msgs.setdefault(sid, [])
        add = new_tail(seen, [T._fp(m) for m in inp])
        new_in = inp[len(inp) - len(add):] if add else []
        for m in new_in + out:
            text.append(m["content"]); seen.append(T._fp(m))
    return {sid: "\n".join(t) for sid, t in msgs.items()}


def score_session(args):
    sid, text, step = args
    pts = list(range(step, len(text), step)) + [len(text)]
    return sid, len(text), [(j, p) + tuple(round(x, 4) for x in score_text(text[:p], DEFAULT_TOP_TERMS)) for j, p in enumerate(pts)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("traces"); ap.add_argument("out_csv")
    ap.add_argument("--char-step", type=int, default=CHAR_STEP); ap.add_argument("--workers", type=int, default=WORKERS)
    a = ap.parse_args()
    texts = session_texts(T.load_spans(io.open(a.traces, encoding="utf-8").read()))
    jobs = [(sid, texts[sid], a.char_step) for sid in sorted(texts, key=lambda k: -len(texts[k]))]
    t0, done, results = time.time(), 0, {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for sid, n, rows in ex.map(score_session, jobs):
            done += 1; results[sid] = rows
            print("%d/%d %s %d chars %d points %.0fs" % (done, len(jobs), sid, n, len(rows), time.time() - t0), file=sys.stderr, flush=True)
    with io.open(a.out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["session.id", "turn_index", "chars", "U", "D", "A", "H"])
        for sid in sorted(results):
            for r in results[sid]:
                w.writerow((sid,) + r)


if __name__ == "__main__":
    main()
