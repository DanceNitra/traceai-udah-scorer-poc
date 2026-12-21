# Round 3: how to read the result

Guanghao Li confirmed points 1, 3, 4 and 5 on 2026-12-21. The page is frozen when its sha256 is published in the issue. After that it does not change.

1. **The rule tested is B.** The frozen rule of round 2 runs next to it, as the reference.
2. **Two figures per language:** clean flagged and replaced found, from `score_round3.py`.
3. **Limits:** B passes in a language when clean flagged is 20% or less and replaced found is 80% or more. The script
   prints `passes`. English and Chinese pass or fail separately.
4. **One run.** No second drand round, and no change of the rule, the limits or the articles after the result.
5. **If the text site does not answer,** the script stops and writes nothing. Run it again later with the same drand
   round: the pages and the replacements stay the same. If it is not possible within 14 days, round 3 is cancelled and
   another text source needs a new freeze.
6. **What the result does not say.** A replaced segment comes from another article, which is an easy change to notice.
   The result says nothing about contradictions (C1, C2), repetition (R) or defects in real conversations.

Result on the 40 development documents (`dev_result.json`), which cannot count as a test:

| Rule | English: clean flagged | English: replaced found | Chinese: clean flagged | Chinese: replaced found |
|---|---|---|---|---|
| frozen | 34 of 58 | 20 of 20 | 29 of 64 | 20 of 20 |
| A | 4 of 58 | 19 of 20 | 21 of 64 | 20 of 20 |
| B | 1 of 58 | 18 of 20 | 13 of 64 | 20 of 20 |

B on Chinese is just over the limit here (20.3%), so this test can fail.

## Freeze list

One comment in the issue publishes, before the drand round:

- the sha256 of `select_round3.py`, `score_round3.py` and this page, as stored in the repository (LF line ends)
- the drand round number, udah-scorer 0.2.1 and py_ecc 8.0.0
- the command. Its `--frozen-at` time is not earlier than that comment, and the drand round is later than both.

After the run, `round3.json` and the result are published with their sha256. `run_frozen.py` belongs to round 2 and is not used here.
