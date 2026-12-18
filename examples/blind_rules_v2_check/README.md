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

## After the second freeze: what can the verdict rules reach?

`check_verdicts.py` takes the refrozen file (sha256 `41c56df9...`), whose section 5 gives the verdict to
thresholds on U, D and A. It uses the same segments and writes `verdicts_check.json`.

    python check_verdicts.py path/to/blind_test_rules_v2.md

| | English | Chinese |
|---|---|---|
| clean segments, highest A | 0.18 | 0.12 |
| one C1 contradiction planted, A above 0.35 | 0 of 85 | 0 of 64 |
| one C2 contradiction planted, A above 0.25 | 0 of 65 | 0 of 58 |
| T fires on neighbours from the same page | 2 of 79 | 11 of 58 |
| T fires on a segment from another page | 120 of 5449 | 459 of 2980 |
| AUC, same page or another page: drop in U | 0.505 | 0.503 |
| AUC, same page or another page: shared terms | 0.863 | 0.830 |

- **C1 and C2.** Without a phrase pair, A passes 0.35 when 6 of 10 sentences have a marker that A counts, and
  0.25 when 5 of 10 have one. The script replaces sentences 4 and 5 with one fixed contradiction. C2 leaves out
  segments that have a closed-list marker next to the planted sentences.
- **T.** U and D of a segment are computed from that segment alone. "Shared terms" is the share of the
  segment's content terms that also occur in the comparison segment. An AUC of 0.5 is no separation.
- **Limits.** These are constructed cases on public text, not the blind set. All pages are Wikipedia policies,
  so "another page" is a moderate change of topic. The cases share segments, so they are not independent.

## Shared terms: the distribution, for the choice of a threshold

`shared_terms.py` writes `shared_terms.json`. The rule form is "T when shared terms < threshold". A segment has at
most 10 content terms by default, so the value moves in steps of about 0.1.

| threshold | clean flagged, English | another page flagged, English | clean flagged, Chinese | another page flagged, Chinese |
|---|---|---|---|---|
| 0.15 | 6 of 79 | 61.0% | 6 of 58 | 61.4% |
| 0.25 | 20 of 79 | 79.5% | 18 of 58 | 72.4% |
| 0.35 | 33 of 79 | 90.8% | 19 of 58 | 83.3% |

- **The segment after a T segment.** At 0.15, when it is compared with the T segment before it, the rule flags it in
  62.2% of the English cases and 65.3% of the Chinese ones. When it is compared with the segment before the T
  segment, the figures are 5.5% and 32.7%.
- **Limits.** The thresholds are counted on the same 12 pages that produced the idea. `leave_one_page_out` in the
  JSON file picks the threshold on the other pages and counts it on the page that was left out.

## The scoring script for round 2

`check_scorer.py` checks `score_blind_v2.py` (sha256 `eaffe5a6...`) against the two frozen rule files. It writes
`scorer_check.json`.

    python check_scorer.py path/to/blind_test_rules_v2

- **Same verdicts.** A second implementation, written from the rule files, gives the same two verdicts as the script
  in all 10161 rows. The rows include constructed segments that reach C1, C2 and "unmeasurable". Seven deliberate
  changes to the script are each noticed by the comparison.
- **Whole pages.** The earlier tables compare pairs of neighbours. Here the script scores whole pages, so a verdict
  also decides which segment the next one is compared with.

| the script on whole pages | English | Chinese |
|---|---|---|
| page as published: clean segments flagged, shared terms | 6 of 79 | 10 of 58 |
| page as published: clean segments flagged, baseline T | 2 of 79 | 13 of 58 |
| one segment replaced from another page: found, shared terms | 222 of 395 | 161 of 290 |
| one segment replaced from another page: found, baseline T | 11 of 395 | 58 of 290 |
| the other segments of those pages flagged, shared terms | 573 of 5540 | 698 of 3080 |
| the other segments of those pages flagged, baseline T | 131 of 5540 | 618 of 3080 |

- **What the script does not check.** It stops when the baseline rule file or the segment length is wrong. It does not
  read the second rule file, and the engine version in its output is fixed text. `run_frozen.py` starts the unchanged
  script only when the script, both rule files and the installed engine are the agreed ones, and it writes a run record.
- **Limits.** This is constructed input on the same 12 public pages, not the blind set. The cases share segments, so
  they are not independent.
