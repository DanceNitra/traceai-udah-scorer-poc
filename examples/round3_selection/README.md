# Round 3: selection of the articles and scoring

`select_round3.py` selects Global Voices articles (CC BY 3.0) and replaces one segment in each document with a segment
of another document. `score_round3.py` scores one rule on them. `READING.md` says how to read the result.

    pip install udah-scorer==0.2.1 py_ecc==8.0.0

Both scripts stop with another engine. `select_round3.py` checks the BLS signature of the drand round with py_ecc.

**For the review**, run it on the development window, posts of 2014 and 2015:

    python select_round3.py --round 5000000 --window dev --documents 20 --out dev.json

Expected: 20 documents per language, 78 English and 84 Chinese segments, sha256 of `dev.json`
`878a0fc2d3388cbb8f90f60b4acb6de7d4c3977662efc231789bb5216cb714c8`. Three runs on 2026-12-20 and 2026-12-21 gave the same
bytes. The file is here too, for when the site does not answer. It is our record, not a separate reproduction.
`dev_list.json` has the articles and the replaced segments without the text. The hash changes if Global Voices edits one
of the posts.

    python score_round3.py dev.json --rule B --out result.json

**For the test**, run it after the freeze with a drand round that is later than the freeze:

    python select_round3.py --round N --window test --documents 120 --out round3.json --frozen-at TIME_OF_THE_FREEZE

**Window of the test: 2009 to 2013.** The first plan was posts from 2016 on, but the Chinese site has only 251 posts
from 2016 to 2025. From 2009 to 2013 it has 3402. No rule was run on posts of these years. `count_window.py` read 250
random posts per language and counted the usable ones: 14 English and 19 Chinese, so about 2137 and 258 in the window.
An earlier check of the filter counted the sentences of 20 posts from June 2011.

## Result of the test

One run on 2026-12-24 from 02:00 to 02:31 UTC, with drand round 6753206 and the three frozen files. 120 documents per
language, posts from January 2009 to December 2013.

| Rule | English: clean flagged | English: replaced found | Chinese: clean flagged | Chinese: replaced found |
|---|---|---|---|---|
| B (tested) | 24 of 352 (6.8%) | 106 of 120 (88.3%) | 91 of 354 (25.7%) | 113 of 120 (94.2%) |
| frozen (reference) | 156 of 352 (44.3%) | 115 of 120 (95.8%) | 207 of 354 (58.5%) | 119 of 120 (99.2%) |

The limits are 20% or less clean flagged and 80% or more replaced found. **B passes in English and fails in Chinese.**

    79a9e65649d5bfbd2acaa57d56484f3e0d7a94e0839eb1f5d6ac2a7d6df6a865  round3.json
    0699309b26ff24bbfc40f2879e8c21df23153b968e495031089d55b09835a960  result_B.json
    dc3d6103bc8af488d74efa40b6d581633e2b0fe257b02d0f6b93f8c42baaaf96  result_frozen.json

**Text credit:** the articles in `dev.json` and `round3.json` are by the authors of Global Voices, CC BY 3.0. The link of each article is in
the file. The text is cut into segments, and one segment per article has a replacement next to it.
