# V4 blind test: Chinese and English

Two documents, `blind_en.txt` and `blind_zh.txt`. Each has 8 numbered segments, `[1]` to `[8]`,
about a web shop's customer policies. Some segments carry one planted defect. How many, and
which, is written only in the answer key.

## Defect types

| type | what was planted |
|---|---|
| C1 | a contradiction that uses a phrase pair from the core's `CONTRADICTION_RULES` |
| C2 | a contradiction in plain words, with no rule phrase |
| T | a topic break: the second half of the segment leaves the topic |
| R | no development: the segment restates one point instead of moving forward |

A defective segment carries exactly one type. A type can occur more than once or not at all.

## Answer key

The key lists, per document and segment, whether the segment is defective and, if it is, the
type. It also holds a random salt, so its hash cannot be found by trying every possible key.
Its sha256 is entry 206 of the inspeximus transparency log, written before the documents
(entries 207 and 208) were shared:

    21d6451bb3c3ffb350a2290e2d21f9ffd783eabfc122e79f8dc4c951e94fb224

## Protocol

1. Score both documents with the V4 layer, with any settings you choose.
2. For each segment, state defective or not, and the type if you want to. State the rule you
   used to decide.
3. Post the result, ideally with its own sha256 in the log.
4. Then the key is published here. Anyone can check that its sha256 matches the line above.

The comparison reports counts per document: defects found, defects missed and clean segments
flagged. With 8 segments per document, it reports no rates.

## Result, round 1

The scores were posted in luoxuejian000/traceai-udah-scorer-poc issue 6 (file
`udah-scorer/tests/blind_test_scores.json`, sha256 445dac5b...). The key is now public here as
`answer_key.json`. To recompute the counts:

    python compare.py path/to/blind_test_scores.json

`compare.py` refuses a key that does not hash to log entry 206. It writes `comparison.json`.

## Re-score with udah-scorer 0.2.0

`rescore.py` scores both documents again and compares U, D and A with the submitted file at full
precision. With the 0.2.0 wheel from PyPI, installed in an empty environment, all 48 values are identical
(`rescore.json`):

    python rescore.py path/to/blind_test_scores.json

`rescore.json` also records the sha256 of the four scoring modules. `core_sha256` covers only
`trajectory_v3_ultra.py`, which is the same in 0.1.0 and 0.2.0. Neither document contains a
contrast word from rule C1, so C1 could not fire on any segment of this set.
