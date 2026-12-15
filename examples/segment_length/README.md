# Segment length: what U, D and A can measure

This is a measurement on clean text. It is not a detection result.

The corpus is 12 policy pages from the English and Chinese Wikipedia, pinned by revision id and sha256 in
`corpus.json`. Each page is cut into consecutive segments of n sentences. Each segment is scored with
`measure_text(segment, extended=True)` from udah-scorer 0.2.0.

Run it:

    pip install udah-scorer==0.2.0
    python fetch_corpus.py
    python segment_length.py

`fetch_corpus.py` downloads the pinned revisions and exits with code 1 if a page differs from `corpus.json`.
`segment_length.py` writes `segment_length.json`.

| sentences per segment | English: U `high` | Chinese: U `high` | A from one sentence with a marker |
|---|---|---|---|
| 5 | 52 of 173 | 95 of 130 | 0.12 |
| 8 | 89 of 108 | 76 of 81 | 0.075 |
| 10 | 80 of 85 | 63 of 64 | 0.06 |
| 15 | 54 of 55 | 41 of 41 | 0.04 |
| 20 | 41 of 41 | 30 of 30 | 0.03 |

- U needs terms that occur in two sentences, so longer segments help it.
- A is 0.6 x (sentences with a marker / sentences) + 0.4 x min(1, 0.3 x phrase pairs). A longer segment lowers the first part.
- The phrase pairs are the five in `CONTRADICTION_RULES`. A contradiction that uses other words adds nothing to A.

The text of the pages is available under CC BY-SA 4.0 from Wikipedia contributors. It is not copied into this folder.
