"""Run score_blind_v2.py only when every input is the agreed one, and record what was used.

    python run_frozen.py RULES_DIR --en blind_en.txt --zh blind_zh.txt --out scores.json

The frozen script is not changed. This wrapper adds the checks that live outside it: the sha256 of the script and of
both rule files, and the installed engine. It writes scores.json (by the script) and scores.json.run.json.
"""
import argparse, hashlib, json, platform, subprocess, sys
from pathlib import Path

import udah_scorer

FILES = {"score_blind_v2.py": "eaffe5a6fd44bf836c55cde2ae12bbfaee253c3dbecc82e55aa782bd83caefc9",
         "blind_test_rules_v2.md": "41c56df9b0113953252d61cc2d37a878814b12e512360aec45fc3e86cbc8928d",
         "blind_test_rules_v2_shared_terms.md": "882ff7aa7ae8edbdfefba9f7ede8e13fe0a16979bb5823687996fcc772715138"}
ENGINE = {"version": "0.2.1", "files_sha256": "a0cbc919e8c9e2e1f272af4a10c4c4f723a247c9c68e11e2db15e3d24dd79566"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def engine_sha():
    """One hash over every Python file of the installed package, so an edited file is noticed too."""
    root = Path(udah_scorer.__file__).parent
    h = hashlib.sha256()
    for p in sorted(root.glob("*.py")):
        h.update(p.name.encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rules_dir", type=Path)
    for a in ("--en", "--zh", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    for name, want in FILES.items():
        if not (a.rules_dir / name).exists() or sha(a.rules_dir / name) != want:
            raise SystemExit("BLOCKED: %s is missing or is not the frozen file" % name)
    engine = {"version": udah_scorer.__version__, "files_sha256": engine_sha()}
    if engine != ENGINE:
        raise SystemExit("BLOCKED: the installed engine is not udah-scorer 0.2.1: %s" % engine)
    subprocess.run([sys.executable, str(a.rules_dir / "score_blind_v2.py"), "--en", a.en, "--zh", a.zh, "--out", a.out], check=True)
    record = {"files": FILES, "engine": engine, "python": platform.python_version(),
              "inputs": {"en": sha(a.en), "zh": sha(a.zh)}, "scores_sha256": sha(a.out)}
    Path(a.out + ".run.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("run record             %s.run.json" % a.out)


if __name__ == "__main__":
    main()
