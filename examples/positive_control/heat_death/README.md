# Semantic heat death set: descriptive run

Input: the 24-trajectory set from EDRN #2 comment 7549947598 (not copied here). Its zip is in the
inspeximus transparency log, entry 160 (`heat_death_zip.log_entry.json`).

Steps, run from a folder holding `data/traceai_export.json`, `data/labels.csv` and `labels_4curve.csv`
(`session.id,label`, built from `labels.csv`):

1. `python -I precheck.py data/traceai_export.json data/labels.csv`: the set's own constraints.
2. `python -m udah_scorer.traceai data/traceai_export.json --out turn_scores.csv` (upstream/main 4af8841).
3. `python ../score_4curve.py turn_scores.csv labels_4curve.csv`: INCONCLUSIVE at 12 per group.
4. `python describe.py ../score_4curve.py turn_scores.csv labels_4curve.csv describe.json`: frozen features, descriptive only.
5. `python robustness.py data/traceai_export.json turn_scores.csv labels_4curve.csv`: turn-matched and tool-line-removed versions.

Nothing here is a pre-registered verdict.

## Whole-session prefix mode (EDRN #2 comment 7558453735)

6. `python prefix_doc.py data/traceai_export.json labels_4curve.csv prefix_doc.json`: the whole session text so far, scored every 10 characters with the engine's `score_text`, as sent and with the tool line removed.
7. `python prefix_doc_lenmatch.py data/traceai_export.json labels_4curve.csv prefix_doc_lenmatch.json`: each pair compared at the shorter session's length.

Both need `udah-scorer/src` and this folder on `PYTHONPATH`.
