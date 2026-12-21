# Round 3: how to read the result (draft, not frozen)

Agree on this page before the freeze. After the freeze it does not change.

1. **One rule is tested.** Guanghao chooses it: A, B or his own. The frozen rule of round 2 runs next to it, as the reference.
2. **Two figures per language:** clean flagged and replaced found, from `score_round3.py`.
3. **Proposed limits:** the rule passes in a language when clean flagged is 20% or less and replaced found is 80% or more.
   English and Chinese pass or fail separately.
4. **One run.** No second drand round, and no change of the rule, the limits or the articles after the result.
5. **What the result does not say.** A replaced segment comes from another article, which is an easy change to notice.
   The result says nothing about contradictions (C1, C2), repetition (R) or defects in real conversations.

Result on the 40 development documents (`dev_result.json`), which cannot count as a test:

| Rule | English: clean flagged | English: replaced found | Chinese: clean flagged | Chinese: replaced found |
|---|---|---|---|---|
| frozen | 34 of 58 | 20 of 20 | 29 of 64 | 20 of 20 |
| A | 4 of 58 | 19 of 20 | 21 of 64 | 20 of 20 |
| B | 1 of 58 | 18 of 20 | 13 of 64 | 20 of 20 |

B on Chinese is at the limit (13 of 64 is 20.3%), so this test can fail.

## Freeze list

`select_round3.py`, `score_round3.py`, this page, the chosen rule, the drand round number, and udah-scorer 0.2.1.
`score_round3.py` checks the engine files. `run_frozen.py` belongs to round 2 and is not used here.
