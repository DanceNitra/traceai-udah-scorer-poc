# False positives on benign conversations

These scripts measure how often udah-scorer flags conversations that are sound. They answer the question raised in run-llama/llama_index#23706: a post-hoc scorer needs a measured false-positive rate on a benign corpus.

Everything runs on the published wheel `udah-scorer==0.1.0`, unchanged, through its own `udah cases` command. There are no model calls.

## Corpus

OpenAssistant oasst1 (Apache-2.0), human-written conversations. From every conversation tree, the scripts follow the path of replies ranked by the oasst1 reviewers as the best ones. Deleted messages and messages that failed review are skipped.

Download the two parquet files into `data/` next to the scripts:

| file | source | sha256 |
|---|---|---|
| `data/oasst1_validation.parquet` | `OpenAssistant/oasst1`, `data/validation-00000-of-00001-134b8fd0c89408b6.parquet` | `24002597bb13a7edd42d92f773762f25e285f72c31a70449393d0ded1dc7b416` |
| `data/oasst1_train.parquet` | `OpenAssistant/oasst1`, `data/train-00000-of-00001-b42a775f407cee45.parquet` | `bbfadf5ed1278ba2208c837fdcad865adf65f5df55d80abadab2745db13fcb5e` |

The scripts need `pyarrow` to read parquet.

## Run

Install the wheel into its own environment, then pass that environment's Python to each script. The first two scripts also need the root of this repository, for the V2 test set and its controls.

```
python -m venv udah && udah/bin/pip install udah-scorer==0.1.0
python fp_benign.py udah/bin/python <repo root>
python drop_signal.py udah/bin/python <repo root>
python heldout.py udah/bin/python
```

Each script writes a `*.result.json` file. The recorded files of 2026-11-28 and 2026-11-29 are in this folder.

## What each script measures

- `fp_benign.py`: the flag H < 0.3 on the last assistant turn, on the 518 conversations of the validation split. It first checks that the same runner reproduces the recorded V2 result (1 of 10 bad replies flagged, 0 of 10 controls). It then picks the threshold that flags about 1 % and 5 % of benign conversations, and counts the V2 cases it still catches.
- `drop_signal.py`: the drop in H from one assistant turn to the next, on the 174 validation conversations with two or more assistant turns, calibrated the same way.
- `heldout.py`: the two thresholds chosen on the validation split, applied unchanged to the train split, which played no part in choosing them.

## Results

The thresholds were chosen on the validation split, so their false-positive rate there holds by construction. The train split gives the honest figure.

| flag | English, train | Chinese, train |
|---|---|---|
| H < 0.3, last turn (package default) | 282 of 3,481 (8.1 %) | 175 of 372 (47.0 %) |
| H < 0.2227, last turn (frozen) | 27 of 3,481 (0.8 %) | 116 of 372 (31.2 %) |
| drop in H > 0.3148 between turns (frozen) | 28 of 1,640 (1.7 %) | 9 of 178 (5.1 %) |

On the 10 V2 cases, both frozen thresholds catch Circular Logic and none of the other nine. The bad reply is lower in H than its own control in 8 of 10 cases, but a live trace has no control to compare with.

## Limits

- These are chats between people and an assistant, not agent traces with tool calls.
- The V2 set has 10 cases, and only one of them is a loop.
- In Chinese, the last-turn threshold flags too many sound answers to be useful. The drop signal holds up better.

The thresholds are frozen in `PREREGISTRATION.md` before any pilot data is scored.
