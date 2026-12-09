# Pre-registration: blind test of 4-curve (U/D/A/H) features vs. H alone for loop detection

**Status:** Draft 2. Frozen once the SHA-256 of this file and `score_4curve.py` is in the transparency log, before any trace is collected.
**Authors:** Guanghao Li, Rastislav Drahoš
**Date:** 2026-12-08

## 1. Objective

Test whether features of the four curves (U, D, A, H) separate agent loops from normal runs better than the H information that the frozen H rule already uses.

This document freezes the comparison method. It does not freeze operational alarm thresholds. Those are derived only after the primary test is unblinded (section 6).

## 2. Data collection and labels

- **Loop group:** traces attached to public LangChain and AutoGen issues in which the reporter describes the agent repeating actions or outputs without progress.
- **Normal group:** traces of the same framework and a comparable task in which the agent finishes without repetition, matched to the loop traces by framework and, where possible, by model.
- **Labels come from the issue text, not from the scores.** Each trace is labelled 1 (loop) or 0 (normal) from the issue and the trace content before `udah-scorer` is run on it. The label file is hashed into the log before scoring.
- **Minimum sample:** at least 50 scored sessions in each group. Below that, the result is reported as inconclusive.
- **Exclusions:** a session is excluded if a turn has no score or if it has fewer than 3 scored turns. Only assistant text is scored, so missing tool output is not a reason to exclude. Every exclusion is counted in the report.

## 3. Features

All features are computed by `score_4curve.py` from the per-turn output of `udah traceai <file> --out csv`, so their definitions are frozen with the script.

| set | features |
|---|---|
| 4-curve | `U_mean`, `D_mean`, `A_mean`, `H_mean`, `A_zero_ratio` (share of turns with A = 0), `D_dir_change_rate` (direction changes of D divided by the number of possible changes) |
| H | `H_last`, `H_drop` (max H minus last H), `H_mean`: the inputs of the frozen H rule |
| length | `n_turns` |

`D_dir_change_rate` is a rate, not a count. Loops are longer by definition, and a count would grow with length alone.

## 4. Model and evaluation

- **Combiner:** `StandardScaler` + `LogisticRegression(lbfgs, C=1.0, max_iter=1000)`, the same for every feature set.
- **Out-of-fold scores:** repeated stratified 5-fold cross-validation, 20 repeats, fixed seed. The folds are identical for every feature set. Each session's score is the mean of its out-of-fold probabilities, so no session is scored by a model fitted on it.
- **Bootstrap:** 10,000 resamples of sessions within each group, over the fixed out-of-fold scores. No model is refitted inside the bootstrap.

## 5. Decision rule

The 4-curve approach counts as better than H alone only if all three hold:

1. The one-sided 95% lower bound of `AUC(4-curve) - AUC(H)` is above 0.
2. The one-sided 95% lower bound of `AUC(4-curve) - AUC(length)` is above 0.
3. The point estimate of `AUC(4-curve) - AUC(H)` is at least 0.05.

Otherwise the result is "not shown". The frozen H thresholds are reported next to the result, unchanged, as context.

## 6. Production rules (after unblinding)

If the 4-curve approach is shown to be better, an operational alarm rule is derived on a stratified 70% split (fixed seed) and checked once on the remaining 30%, without further tuning.

## 7. Reproducibility

- `score_4curve.py` fixes every seed, so a replay gives the same numbers.
- The SHA-256 of this file, `score_4curve.py` and the label file go into the inspeximus transparency log before scoring.
- All results, positive or negative, are published with the sample counts, exclusions, AUCs and bootstrap bounds.
