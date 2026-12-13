"""Runs the six V4 gate texts (from Guanghao's comment on edrn-dmrg-verification#2) through the
unchanged core and through the reference wrapper udah_scorer.measure. Writes gate_texts.json.

Run from the repository root: PYTHONPATH=udah-scorer/src python examples/v4_gate_texts/run_gate_texts.py
"""
import hashlib, json
from pathlib import Path
from udah_scorer import trajectory_v3_ultra as core
from udah_scorer.measure import measure_text

HERE = Path(__file__).resolve().parent
rows = {}
for path in sorted((HERE / "texts").glob("*.txt")):
    text = path.read_text(encoding="utf-8").strip()
    u, d, a, h = core.score_text(text)
    m = measure_text(text)
    rows[path.stem] = {"core": {"U": round(u, 4), "D": round(d, 4), "A": round(a, 4), "H": round(h, 4)},
                       "measure": m}
    cell = lambda k: f"{k}={'None' if m[k]['value'] is None else round(m[k]['value'], 4)}({m[k]['confidence']})"
    print(f"{path.stem:18} sent={m['U']['provenance']['n_sentences']} terms={m['U']['provenance']['n_terms']} "
          f"core U={u:.3f} D={d:.3f} A={a:.3f} | {cell('U')} {cell('D')} {cell('A')}")
core_file = Path(core.__file__)
out = {"core_sha256": hashlib.sha256(core_file.read_bytes()).hexdigest(), "rows": rows}
(HERE / "gate_texts.json").write_bytes((json.dumps(out, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
