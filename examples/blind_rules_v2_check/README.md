# Frozen rules v2: can they be applied without a gap?

`check_rules.py` applies the definitions in `blind_test_rules_v2.md` (sha256 `120c70a2...`) to ordinary policy
text. It is a check of the rules. It is not a detection result, and no text here comes from a blind set.

The corpus is the one in `../segment_length`: 12 policy pages from the English and Chinese Wikipedia, cut into
consecutive segments of 10 sentences.

    pip install udah-scorer==0.2.1
    python ../segment_length/fetch_corpus.py
    python check_rules.py path/to/blind_test_rules_v2.md

The script refuses a rules file with any other sha256. It writes `rules_check.json`.

| | English | Chinese |
|---|---|---|
| segments of 10 sentences | 85 | 64 |
| characters per segment, shortest to longest | 869 to 2369 | 234 to 651 |
| range in the rules | 1200 to 1600 | 800 to 1200 |
| segments inside that range | 50 | 0 |
| segments with a marker from the closed list | 52 | 30 |
| sentence pairs that fit neither C1 nor C2 | 774 of 3825 | 588 of 2880 |

- **Sentence pairs.** The script takes every pair of sentences in every segment and asks which definition would
  cover a contradiction between them. C1 needs a marker in one of the two sentences or next to one of them.
  C2 needs a segment with no marker at all. A pair fits neither when the segment has a marker somewhere else.
- **Markers.** The core's A does not count 11 of the 22 markers in the closed list. `rules_check.json` names them.
