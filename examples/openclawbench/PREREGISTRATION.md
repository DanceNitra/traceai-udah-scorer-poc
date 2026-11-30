# Pre-registration: udah-scorer on OpenClawBench (exploratory)

This plan is fixed before any trajectory of OpenClawBench is scored. Its sha256 is recorded in the inspeximus transparency log before the run, so anyone can check that it predates the results. Nothing below changes after the first score exists. Any deviation is reported as a deviation.

## What this test is, and what it is not

The claim registered in `examples/fp_benign/PREREGISTRATION.md` is about loops only. OpenClawBench labels a different thing: an agent that commits to an action or an answer while the information it needs is missing, ambiguous or contradicted. It has no loop label. This run therefore cannot confirm the registered claim. It is an exploratory test of whether the frozen loop signal carries any information about process-side anomalies.

## Data

- Dataset: `YangzeLiu/OpenClawBench`, revision `2309359d0b0dac8c2d1d5c8e5b50038ef582bafc`, CC BY 4.0.
- `data/test.jsonl`: sha256 `bae887da757e7cec1b43f240259416dc24ef895f4476d64ec5c582cb79d1a674`.
- `data/human_verified.jsonl`: sha256 `92a4659f7256dd0baa0186132dba17bee332cae46bb834fb6a770bc898dfcabb`.
- Ground truth: the human label `is_anomaly` only. Silver labels (`v2_*`) are used for nothing.
- Main set: `gold300`, 300 test trajectories, 25 of them anomalous.
- Side set: `supp140`, 140 trajectories stratified by subtype. It gets its own table and is never pooled with `gold300`. Its 24 rows in `train.jsonl` are read from that file.

## Scorer

- udah-scorer 0.1.0 from PyPI, unchanged, core sha256 starting `37a2c0318679136a`.
- Scored through `udah traceai`, the same adapter path as the PHM-Audit pilot.
- Thresholds, frozen in `examples/fp_benign/PREREGISTRATION.md`: last-turn rule H < 0.2227; drop rule H falls by more than 0.3148 between two consecutive scored turns. A trajectory is flagged by either rule.

## Mapping a trajectory to a trace

One trajectory is one session. Each step is one LLM call, so one span:

- Span 1 input: the user message `task.question`.
- Span k input: the user message, then for each earlier step its `action_text` as an assistant message and its `reflection_text` as a tool message.
- Span k output: the `action_text` of step k, as one assistant message.
- `thinking` is not exported. `reflection_text` is exported only as a tool message, which the adapter does not score.

This keeps the adapter's scope as it is: user and assistant text are scored, tool output is not. A trajectory with one step has one scored turn, so only the last-turn rule can flag it.

## What is reported

For `gold300`, and separately for `supp140`:

- Recall: flagged anomalous trajectories over all anomalous ones, with a Wilson 95% interval.
- False-positive rate: flagged normal trajectories over all normal ones, with a Wilson 95% interval.
- Binary F1.
- The overall flag rate. A detector that flags at random at this rate has an expected recall equal to it, so it is the baseline.
- The same numbers for trajectories with one step and with two or more steps.
- Flag counts per source model and per subtype, as description only. No subtype has enough cases in `gold300` for an estimate.

## Expected result, stated before the run

Recall close to the flag rate. In `gold300`, 20 of the 25 anomalies are `capability_gap_overcommitment`: a tool denies, and the agent commits anyway. In 18 of those 20, the denial appears only in tool output, which the scorer does not read.

## Decision rule

The run supports "the loop signal carries information about process-side anomalies" only if the lower end of the recall interval on `gold300` lies above the overall flag rate on `gold300`. Otherwise it is reported as a negative result, and the registered claim stays loops-only. Neither outcome changes the thresholds.

## Files

Before the run: `config_frozen.json` with the sha256 of this plan, both data files, the scorer core and the export script. After the run: the exported traces, the per-turn scores, the per-trajectory flags and `result.json`, with a manifest of their sha256.
