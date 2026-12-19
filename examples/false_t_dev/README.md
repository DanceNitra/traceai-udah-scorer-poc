# False T verdicts: a development measurement

The shared-terms rule (share of the segment's 10 top terms found in the comparison segment < 0.15) on public text that
neither of us wrote. One segment of 10 sentences is replaced by one from another document of the same source.

| | news, English | news, Chinese | policy pages, English | policy pages, Chinese |
|---|---|---|---|---|
| frozen rule: clean segments flagged | 156 of 305 | 86 of 217 | 6 of 79 | 10 of 58 |
| frozen rule: replaced segment found | 1456 of 1525 | 1077 of 1085 | 233 of 395 | 163 of 290 |
| A. lower case on both sides: clean segments flagged | 66 of 305 | 61 of 217 | 2 of 79 | 10 of 58 |
| A: replaced segment found | 1418 of 1525 | 1075 of 1085 | 200 of 395 | 163 of 290 |
| B. A, and compared with every other segment, best value: clean segments flagged | 26 of 305 | 37 of 217 | 0 of 79 | 2 of 58 |
| B: replaced segment found | 1242 of 1525 | 1055 of 1085 | 34 of 395 | 78 of 290 |

- **News** is Global Voices (CC BY 3.0), 200 posts per language published before 2016, of which 82 English and 73 Chinese
  ones have at least 3 segments. **Policy pages** are the 12 pages in `../segment_length`.
- These variants were chosen on this text, so the figures are optimistic. Posts from 2016 on were not used.
- `false_t.json` also has 20 and 40 terms, and thresholds from 0.05 to 0.70.

To recompute, after `../segment_length/fetch_corpus.py`, with udah-scorer 0.2.1:

    python fetch_gv.py      # compare with gv_dev_index.json: links and sha256 of the texts used
    python false_t.py
