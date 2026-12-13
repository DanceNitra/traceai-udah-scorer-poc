"""Language extension outside the core: sentence pre-split and terms for more scripts.

The core is not changed. Its compute_u and compute_d accept a term list, and its sentence splitter
splits on newlines. This module uses both doors:

  presplit(text)          puts a newline after . ! ? or the ellipsis when whitespace follows,
                          except after a known abbreviation, so the core splits English and
                          Russian sentences
  extract_terms_any(text) the core's ranking, over Latin, Cyrillic and Greek words and over
                          2 to 4 character runs of Chinese characters and of katakana

Hiragana is not read: in Japanese it carries mostly grammar. A has no extension, because its
markers exist only in English and Chinese.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import List, Tuple

from . import trajectory_v3_ultra as core

ABBREVIATIONS = {"dr", "mr", "mrs", "ms", "prof", "st", "vs", "etc", "e.g", "i.e", "no", "fig",
                 "т.е", "т.д", "г", "гг", "др", "проф", "ул"}
_END_RE = re.compile(r"([.!?\u2026])(\s+)(?=\S)")
_LETTERS = "A-Za-z\u00C0-\u024F\u0370-\u03FF\u0400-\u04FF"
WORD_ANY_RE = re.compile(r"[%s][%s\-]{2,}" % (_LETTERS, _LETTERS))
KATAKANA_RUN_RE = re.compile(r"[\u30A0-\u30FF]{2,}")
RUSSIAN_STOP = {
    "что", "это", "как", "для", "его", "она", "они", "оно", "при", "так", "уже", "все", "всех",
    "был", "была", "были", "быть", "будет", "этот", "эта", "эти", "того", "чтобы", "если",
    "или", "также", "только", "между", "через", "когда", "который", "которые", "наш", "нашу",
}


def presplit(text: str) -> str:
    def repl(m: re.Match) -> str:
        before = text[:m.start(1)]
        word = re.findall(r"[\w.]+$", before)
        if m.group(1) == "." and word and word[0].lower().rstrip(".") in ABBREVIATIONS:
            return m.group(0)
        return m.group(1) + "\n"
    return _END_RE.sub(repl, text)


def extract_terms_any(text: str, top_n: int = core.DEFAULT_TOP_TERMS) -> List[str]:
    candidates: Counter = Counter()
    for word in WORD_ANY_RE.findall(text):
        lowered = word.lower()
        if lowered not in core.ENGLISH_STOP and lowered not in RUSSIAN_STOP:
            candidates[lowered] += 1
    for pattern in (core.CJK_RUN_RE, KATAKANA_RUN_RE):
        for run in pattern.findall(text):
            for size in (2, 3, 4):
                for i in range(len(run) - size + 1):
                    gram = run[i:i + size]
                    if gram not in core.CHINESE_STOP:
                        candidates[gram] += 1
    ranked = sorted(candidates.items(),
                    key=lambda kv: (kv[1] * max(1, len(kv[0]) - 1), len(kv[0])), reverse=True)
    return [term for term, _ in ranked[:top_n]]


def prepare(text: str, top_n: int = core.DEFAULT_TOP_TERMS) -> Tuple[str, List[str]]:
    """Pre-split text and its terms, ready for the core's compute_u(text, terms) and compute_d."""
    split = presplit(text)
    return split, extract_terms_any(split, top_n)


def extended_letter_share(text: str) -> float:
    read = total = 0
    for ch in text:
        if not ch.isalpha():
            continue
        total += 1
        o = ord(ch)
        if (ch.isascii() or 0x00C0 <= o <= 0x024F or 0x0370 <= o <= 0x04FF
                or 0x4E00 <= o <= 0x9FFF or 0x30A0 <= o <= 0x30FF):
            read += 1
    return read / total if total else 1.0
