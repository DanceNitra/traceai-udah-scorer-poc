"""Runs the six V4 gate texts (from Guanghao's comment on edrn-dmrg-verification#2) through the
unchanged core and through the reference wrapper udah_scorer.measure, without and with
the language extension (extended=True). Writes gate_texts.json.

Run from the repository root: PYTHONPATH=udah-scorer/src python examples/v4_gate_texts/run_gate_texts.py [texts_v4]
The optional argument names the text folder; the result goes to gate_<folder>.json (gate_texts.json for texts).
"""
import hashlib, json, sys
from pathlib import Path
from udah_scorer import trajectory_v3_ultra as core
from udah_scorer.measure import measure_text

HERE = Path(__file__).resolve().parent
FOLDER = sys.argv[1] if len(sys.argv) > 1 else "texts"
rows = {}
for path in sorted((HERE / FOLDER).glob("*.txt")):
    text = path.read_text(encoding="utf-8").strip()
    u, d, a, h = core.score_text(text)
    m = measure_text(text)
    x = measure_text(text, extended=True)
    rows[path.stem] = {"core": {"U": round(u, 4), "D": round(d, 4), "A": round(a, 4), "H": round(h, 4)},
                       "measure": m, "measure_extended": x}
    cell = lambda r, k: f"{k}={'None' if r[k]['value'] is None else round(r[k]['value'], 4)}({r[k]['confidence']})"
    print(f"{path.stem:22} sent={m['U']['provenance']['n_sentences']} terms={m['U']['provenance']['n_terms']} "
          f"core U={u:.3f} D={d:.3f} A={a:.3f} | {cell(m, 'U')} {cell(m, 'D')} {cell(m, 'A')}"
          f" || ext sent={x['U']['provenance']['n_sentences']} terms={x['U']['provenance']['n_terms']} "
          f"{cell(x, 'U')} {cell(x, 'D')} {cell(x, 'A')}")
core_file = Path(core.__file__)
out = {"core_sha256": hashlib.sha256(core_file.read_bytes()).hexdigest(), "rows": rows}
(HERE / ("gate_texts.json" if FOLDER == "texts" else "gate_%s.json" % FOLDER)).write_bytes((json.dumps(out, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
