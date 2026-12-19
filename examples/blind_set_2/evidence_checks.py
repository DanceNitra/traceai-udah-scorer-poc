"""Do checks K1 to K5 of evidence_pack_template.md notice an edited result?

    python evidence_checks.py RULES_DIR scores.json scores.json.run.json

Only temporary copies are edited. Two more checks are compared with K1 to K5: a new run of the frozen script, and the
sha256 of scores.json that was published in the issue before the key. Writes evidence_checks.json.
"""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLISHED = "9c319ef8a19bfd22303577c358a54893f73c0b733c2bedc155e235f6fe3b76bf"
rules, scores_path, run_path = map(Path, sys.argv[1:4])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
tmp = Path(tempfile.mkdtemp()); s, r = tmp / "scores.json", tmp / "scores.json.run.json"
engine = load(run_path)["engine"]
subprocess.run([sys.executable, str(HERE.parent / "blind_rules_v2_check" / "run_frozen.py"), str(rules), "--en", str(HERE / "blind_en.txt"),
                "--zh", str(HERE / "blind_zh.txt"), "--out", str(tmp / "again.json")], check=True, stdout=subprocess.DEVNULL)
again = load(tmp / "again.json")

out = {}
for name in ("original", "verdict edited", "verdict edited, run record updated"):
    raw, run = scores_path.read_bytes(), load(run_path)
    if name != "original":
        d = json.loads(raw); d["en"][5]["verdict_new"] = "C1"
        raw = (json.dumps(d, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    if "updated" in name:
        run["scores_sha256"] = hashlib.sha256(raw).hexdigest()
    s.write_bytes(raw); r.write_text(json.dumps(run), encoding="utf-8")
    compare = subprocess.run([sys.executable, str(HERE / "compare_v2.py"), str(s), str(r), str(HERE / "answer_key.json")], capture_output=True)
    out[name] = {"K1": all(sha(HERE / ("blind_%s.txt" % l)) == run["inputs"][l] for l in ("en", "zh")),
                 "K2": all(sha(rules / f) == h for f, h in run["files"].items()),
                 "K3": run["engine"] == engine, "K4": run["scores_sha256"] == sha(s), "K5": compare.returncode == 0,
                 "new run gives the same verdicts": all(load(s)[l] == again[l] for l in ("en", "zh")),
                 "sha256 published before the key": sha(s) == PUBLISHED}
    print(name, out[name])
(HERE / "evidence_checks.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
