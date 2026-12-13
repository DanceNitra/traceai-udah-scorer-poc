"""Reference honesty wrapper: each of U, D and A as value, confidence and provenance.

The core is not changed. Its scores are kept as they are. When the core returned a default instead
of a measurement, value is None, so no downstream statistic or plot can use it.

confidence:
  high      the core measured the dimension from the text
  degraded  measured, but part of the value is a default (U) or the measure is binary (A)
  failed    nothing was measured; value is None

extended=True first applies multilingual.prepare: the core then also splits English and Russian
sentences and reads Cyrillic, Greek and katakana terms. U and D still come from the core's own
compute_u and compute_d. A keeps the core's markers, so it stays failed outside English and Chinese.
"""
from __future__ import annotations

from typing import Dict, Optional, Sequence

from . import trajectory_v3_ultra as core
from . import multilingual
from .validity import SUPPORTED_SHARE_MIN, _letter_shares

U_MEASURED_SHARE_MIN = 0.5


def _dim(value: Optional[float], confidence: str, **provenance) -> Dict[str, object]:
    return {"value": value, "confidence": confidence, "provenance": provenance}


def measure_text(text: str, top_terms: int = core.DEFAULT_TOP_TERMS,
                 terms: Optional[Sequence[str]] = None, extended: bool = False) -> Dict[str, object]:
    if extended:
        text, ext_terms = multilingual.prepare(text, top_terms)
        if terms is None:
            terms = ext_terms
    if terms is None:
        terms = core.extract_terms(text, top_terms)
    sentences = core.split_sentences(text)
    letters = _letter_shares(text)
    total = sum(letters.values())
    supported = (letters["latin"] + letters["cjk"]) / total if total else 1.0
    script_ok = not total or supported >= SUPPORTED_SHARE_MIN
    ud_ok = script_ok
    if extended:
        ud_ok = multilingual.extended_letter_share(text) >= SUPPORTED_SHARE_MIN
    stage = {"n_sentences": len(sentences), "n_terms": len(terms),
             "supported_letter_share": round(supported, 4), "extended": extended}

    repeated = [t for t in terms if sum(1 for s in sentences if t in s) >= 2]
    u_core = core.compute_u(text, terms)
    if not terms or not repeated:
        u = _dim(None, "failed", core_value=u_core, terms_in_two_sentences=0, **stage)
    else:
        share = len(repeated) / len(terms)
        measured_only = core.compute_u(text, repeated)
        u = _dim(u_core, "high" if share >= U_MEASURED_SHARE_MIN else "degraded",
                 terms_in_two_sentences=len(repeated), default_share=round(1 - share, 4),
                 u_measured_terms_only=round(measured_only, 4), **stage)

    positions = sum(1 for t in terms if t and text.find(t) >= 0)
    d_core = core.compute_d(text, terms)
    d = (_dim(None, "failed", core_value=d_core, positions=positions, **stage) if positions <= 1
         else _dim(d_core, "high", positions=positions, **stage))

    a_core = core.compute_a(text)
    if not script_ok:
        a = _dim(None, "failed", core_value=a_core, reason="markers exist only in Latin and Chinese", **stage)
    elif len(sentences) <= 1:
        a = _dim(a_core, "degraded", reason="one sentence: marker density is 0 or 1", **stage)
    else:
        a = _dim(a_core, "high", **stage)

    if not ud_ok:
        for dim in (u, d):
            if dim["value"] is not None:
                dim["confidence"] = "degraded"
    return {"U": u, "D": d, "A": a}
