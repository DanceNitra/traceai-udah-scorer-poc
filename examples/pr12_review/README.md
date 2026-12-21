# Review of pull request 12 (udah-scorer 0.2.2)

`review_pr12.py` scores the same public text with udah-scorer 0.2.1 and with the branch of the pull request
(commit `f04298b`), and runs the unchanged `score_blind_v2.py` with both. The text is the development text of
`../false_t_dev` and blind set 2: 842 segments. The results are in `engine_compare.json`.

| Text | Segments | U changed | D changed | Baseline verdict changed | Shared terms verdict changed | Median U, 0.2.1 and 0.2.2 |
|---|---|---|---|---|---|---|
| policy pages en | 85 | 73 | 60 | 2 | 0 | 0.510, 0.438 |
| policy pages zh | 64 | 1 | 7 | 1 | 0 | 0.163, 0.163 |
| Global Voices before 2016 en | 387 | 335 | 368 | 20 | 1 | 0.737, 0.560 |
| Global Voices before 2016 zh | 290 | 130 | 253 | 22 | 0 | 0.476, 0.434 |
| blind set 2 en | 8 | 8 | 8 | 0 | 0 | 0.607, 0.563 |
| blind set 2 zh | 8 | 0 | 0 | 0 | 0 | 0.263, 0.263 |
| all | 842 | 547 | 696 | 45 | 1 | |

- A does not change in any segment.
- Chinese text without Latin letters keeps its scores. Chinese text with Latin letters, such as names, does not.
- The 42 tests of the branch pass, and the two copies of the core are identical.
- `presplit` now joins two sentences when the first one ends with `p.m.`, `U.S.` or `Inc.`. The old version split them.
- `run_frozen.py` stops with version 0.2.2 and writes no result.

The development posts come from Global Voices (CC BY 3.0). Run `../false_t_dev/fetch_gv.py` first.

**Follow-up commit `a9fd4c1`** (`engine_compare_a9fd4c1.json`): `presplit` splits again after `p.m.`, `U.S.` and `Inc.` when the
next word starts with a capital letter, and the 43 tests pass. On the same 842 segments, U changes in 545, D in 696, A in 0, the
baseline verdict in 45, and the shared terms verdict in 0. "The U.S. President spoke." is still split after "U.S.", as in 0.2.1.
