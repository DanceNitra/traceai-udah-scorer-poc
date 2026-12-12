"""Which languages the scorer core measures, and which it scores from defaults.

The same three-sentence text in English (as one paragraph, and one sentence per line), Chinese and
Japanese (natural mixed script, and a katakana-heavy variant). For each: the sentences the core
finds, the terms it extracts, U and D, and the validity check. The core is the pinned
trajectory_v3_ultra.py; its sha256 is recorded so the run is tied to the code that ran.
"""
import hashlib, json, os, sys
# Run from anywhere: UDAH_SRC points at udah-scorer/src (default: the repository layout).
sys.path.insert(0, os.environ.get("UDAH_SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "udah-scorer", "src")))
from udah_scorer import core, validity as V

CORE = core.__file__
TEXTS = {
    "en_paragraph": "The model reads the data and checks for errors. If there are errors, the model "
                    "reads the data again. Checking the data matters.",
    "en_one_sentence_per_line": "The model reads the data and checks for errors.\nIf there are errors, "
                                "the model reads the data again.\nChecking the data matters.",
    "zh": "这个模型读取数据并检查错误。如果有错误，模型会重新读取数据。数据检查很重要。",
    "ja_mixed": "このモデルはデータを読み込んで、エラーを確認します。エラーがあれば、モデルはデータを再度読み込みます。"
                "データの確認は重要です。",
    "ja_katakana": "ユーザーがファイルをアップロードすると、システムはファイルをチェックします。ファイルにエラーがあれば、"
                   "システムはユーザーにメッセージを送ります。",
}
out = {
    "core_file": CORE.replace("\\", "/").split("/src/")[-1],
    "core_sha256": hashlib.sha256(open(CORE, "rb").read()).hexdigest(),
    "sentence_split_pattern": core.SENTENCE_SPLIT_RE.pattern,
    "word_pattern": core.WORD_RE.pattern,
    "cjk_pattern": core.CJK_RUN_RE.pattern,
    "texts": {},
}
for name, text in TEXTS.items():
    terms = core.extract_terms(text)
    chk = V.check_text(text, top_terms=core.DEFAULT_TOP_TERMS)
    out["texts"][name] = {
        "sentences": len(core.split_sentences(text)),
        "n_terms": len(terms),
        "terms": terms,
        "U": round(core.compute_u(text, terms), 4),
        "D": round(core.compute_d(text, terms), 4),
        "valid": chk["valid"],
        "reasons": chk["reasons"],
        "supported_letter_share": round(chk["supported_letter_share"], 4),
    }
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "language_check.json"), "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)
for k, v in out["texts"].items():
    print(k, v["sentences"], v["n_terms"], v["U"], v["D"], v["valid"], v["reasons"], v["supported_letter_share"])
print("core_sha256", out["core_sha256"])
