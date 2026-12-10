# Confirmatory run, 200 Loop + 200 Normal SWE-agent sessions

Scored once on 2026-12-10, after the labels (log entry 168) and the traces (log entry 169) were logged.
The traces are 37 MB, so they are not stored here. `../swe_agent/extract_swe_agent.py convert DATA_DIR OUT confirm` rebuilds them byte for byte from `nebius/SWE-agent-trajectories`.

| file | what |
|---|---|
| `run_confirm.sh` | the exact run: analyses A (adapter), B (all spans), C (whole-session prefix), each through the frozen `score_4curve.py` |
| `A_report.json`, `B_report.json`, `C_report.json` | the three reports (log entries 170-172) |
| `verify_independent.py`, `.json` | independent recompute and a label-shuffle control (script: log entry 176; result: log entry 174) |
| `timing.json` | wall time per step (log entry 175) |
| `B_check.log` | analysis B agrees with A on every span A kept |
| `C.log` | per-session progress of analysis C |
| `B_all_spans.csv`, `C_prefix.csv` | per-point scores of B and C; A's 16 MB CSV is rebuilt by `run_confirm.sh` |
