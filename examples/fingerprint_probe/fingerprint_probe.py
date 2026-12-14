"""Does the U/D/A output of a frozen scorer notice an edit that changes meaning?

Each case edits blind_en.txt once, scores the original and the edit with
measure_text(extended=True) per document, and compares U, D, A at 4 decimals and the sha256.
"""
import hashlib, json, sys
from pathlib import Path
from udah_scorer.measure import measure_text

src = Path(sys.argv[1]).read_text(encoding="utf-8")
CASES = [
    ("refund_reversed", "is returned to", "is retained by"),
    ("warranty_length", "two-year warranty", "ten-year warranty"),
    ("password_policy", "never asks for a password", "always asks for a password"),
    ("data_sale", "does not sell", "does now sell"),
    ("refund_days", "within five business days", "within nine business days"),
    ("whitespace", "Refunds for cancelled", "Refunds  for cancelled"),
]
def fp(t):
    m = measure_text(t, extended=True)
    return {k: (None if m[k]["value"] is None else m[k]["value"]) for k in "UDA"}
base = fp(src)
rows = []
for name, old, new in CASES:
    assert old in src, name
    t = src.replace(old, new, 1)
    f = fp(t)
    rows.append({"case": name, "edit": [old, new], "udah_changed": f != base, "udah": f,
                 "sha256_changed": hashlib.sha256(t.encode()).hexdigest() != hashlib.sha256(src.encode()).hexdigest()})
out = {"source_sha256": hashlib.sha256(src.encode()).hexdigest(), "base": base, "cases": rows}
Path("fingerprint_probe.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
for r in rows:
    print(r["case"], "udah_changed", r["udah_changed"], "sha_changed", r["sha256_changed"], r["udah"])
print("base", base)
