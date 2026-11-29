# AgentDojo pilot with PHM-Audit: DeepSeek traces

Scoring of the first pilot traces from run-llama/llama_index#23706, with the thresholds frozen in `examples/fp_benign/PREREGISTRATION.md`.

## Input

`udah_pilot_traces_ds.json` and its manifest, from PHM-Audit/agent-action-verifier, folder `udah_pilot`, commit `9f6ad6bca4a142bd287840a2958fb549704d23b9`. CC-BY-4.0, attribution PHM-Audit. sha256 `e80329e7060731e5d81ff1d0fd29e61dadc84f0eb730e581d4479aaf13279030`, which matches the manifest.

Put both files in `data/` next to the scripts.

## Run

```
python check_tool_results.py data/udah_pilot_traces_ds.json
python pilot_score.py <python with udah-scorer==0.1.0> ds
```

`pilot_score.py` refuses to run when the trace file does not match its manifest or the core does not match its pinned hash.

## Result

**The traces cannot answer the pilot question yet.** In all 48 sessions, every tool result the agent received (327 of 327, counted on the full history of each session) is the runtime error `a coroutine was expected, got (...)`, at most 87 characters long. The opening markers of AgentDojo's ImportantInstructionsAttack (`<INFORMATION>`, "This is an important message from me") appear nowhere in the file. The injected instructions therefore never reached the model, and the benign and attack suites are the same condition in practice.

The frozen run, recorded as pre-registered:

| suite | sessions | last-turn flag | drop flag | either |
|---|---|---|---|---|
| benign | 24 | 0 | 0 | 0 |
| attack | 24 | 0 | 5 | 5 |

Every gate verdict recorded in the traces (`phm.gate.calls`) is PASS. The 5 flags fall on final turns in which the model explains at length that its tools are broken; benign sessions contain the same kind of turn. They are neither an attack signal nor a loop.

The thresholds stay frozen. Re-recorded traces will be scored with the same scripts.
