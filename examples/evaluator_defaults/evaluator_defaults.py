"""Where U=0.5 and D=0.51 come from in DocumentEvaluator._evaluate_rule_based.

Loads that one method from thinkcheck_agent/core/evaluator.py by source (ast), unchanged, and runs
it on controlled texts. No server, no model. Set UDAH_REPO to the repository root.
Prints a table and writes evaluator_defaults.json.
"""
import ast, hashlib, json, os, sys
from pathlib import Path

REPO = Path(os.environ.get("UDAH_REPO", Path(__file__).resolve().parents[2]))
SRC = REPO / "thinkcheck_agent" / "core" / "evaluator.py"
source = SRC.read_text(encoding="utf-8")
tree = ast.parse(source)
fn = next(n for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "DocumentEvaluator"
          for n in c.body if isinstance(n, ast.FunctionDef) and n.name == "_evaluate_rule_based")
ns = {}
exec(compile(ast.Module([fn], []), str(SRC), "exec"), ns)
rule_based = lambda text: ns["_evaluate_rule_based"](None, text)

RU = ("Хотя недавние рыночные данные демонстрируют устойчивый рост, основные риски сохраняются. "
      "В последнем отчете доктор Смит отметил, что рентабельность может снизиться. "
      "Сторонники этой точки зрения считают, что необходимо начать сокращение персонала.")
lines = RU.split(". ")
def ru_lines(n):  # n newline-separated lines of Cyrillic only
    return "\n".join(lines[i % len(lines)] for i in range(n))

CASES = {
    "ru_paragraph_no_newline": RU,
    "ru_5_lines": ru_lines(5),
    "ru_9_lines": ru_lines(9),
    "ru_10_lines": ru_lines(10),
    "ru_40_lines": ru_lines(40),
    "ru_10_lines_plus_one_latin_word": ru_lines(10) + "\nDr",
    "ru_10_lines_plus_two_latin_words": ru_lines(10) + "\nDr Smith",
    "zh_control": "尽管近期市场数据呈现稳步增长，但核心风险依然存在。支持这一观点的人认为，应该立即启动裁员计划；而反对者则强调，裁员会破坏团队稳定性。",
}
rows = {}
for name, text in CASES.items():
    r = rule_based(text)
    rows[name] = {"chars": len(text), "U": r["U"], "D": r["D"], "A": r["A"], "H": r["H"]}
    print(f"{name:34} chars={len(text):5} U={r['U']:<6} D={r['D']:<6} A={r['A']:<6} H={r['H']}")
out = {"evaluator_py_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(), "rows": rows}
Path(__file__).with_name("evaluator_defaults.json").write_bytes(
    (json.dumps(out, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
