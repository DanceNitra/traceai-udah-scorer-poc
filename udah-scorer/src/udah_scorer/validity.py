"""Flags scores that the core computed from defaults instead of from the text.

The core extracts terms only from Latin words (WORD_RE) and CJK runs (CJK_RUN_RE). For any other
script, such as Cyrillic, it finds no terms. compute_u then returns 1.0 and compute_d returns 0.0,
so H is constant whatever the text says, and nothing reports it. This module does not change any
score. It says, for one scored text, whether U and D were measured or defaulted, and why.

Reasons:
  no_terms            no term was extracted: U is the default 1.0 and D the default 0.0
  unsupported_script  most letters are outside the scripts the core reads (Latin, CJK)
  d_single_position   at most one term occurs in the text: D is the default 0.0
  u_no_repeated_term  no term occurs in two sentences: U is the default 1.0
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from . import trajectory_v3_ultra as core

SUPPORTED_SHARE_MIN = 0.5


def _letter_shares(text: str) -> Dict[str, int]:
    latin = cjk = other = 0
    for ch in text:
        if not ch.isalpha():
            continue
        if ("a" <= ch.lower() <= "z"):
            latin += 1
        elif "一" <= ch <= "鿿":
            cjk += 1
        else:
            other += 1
    return {"latin": latin, "cjk": cjk, "other": other}


def check_text(text: str, top_terms: int = core.DEFAULT_TOP_TERMS,
               terms: Optional[Sequence[str]] = None) -> Dict[str, object]:
    """Validity of the U and D the core gives for this text. valid is False when any reason applies."""
    if terms is None:
        terms = core.extract_terms(text, top_terms)
    reasons: List[str] = []
    letters = _letter_shares(text)
    total = sum(letters.values())
    supported = (letters["latin"] + letters["cjk"]) / total if total else 1.0
    if total and supported < SUPPORTED_SHARE_MIN:
        reasons.append("unsupported_script")
    if not terms:
        reasons.append("no_terms")
    else:
        if sum(1 for t in terms if t and text.find(t) >= 0) <= 1:
            reasons.append("d_single_position")
        sentences = core.split_sentences(text)
        if not any(sum(1 for s in sentences if t in s) >= 2 for t in terms):
            reasons.append("u_no_repeated_term")
    return {"valid": not reasons, "reasons": reasons, "n_terms": len(terms),
            "supported_letter_share": round(supported, 4)}
