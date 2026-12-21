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

**Text credit:** the articles in `dev.json` are by the authors of Global Voices, CC BY 3.0. The link of each article is in
the file. The text is cut into segments, and one segment per article has a replacement next to it.
