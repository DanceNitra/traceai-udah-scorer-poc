# Blind set 2: English and Chinese

Two documents, `blind_en.txt` and `blind_zh.txt`, for the frozen rules in `blind_test_rules_v2` (upstream commit
99439b7). Each document has 8 segments of 10 sentences and stays on one subject: the rules of a city library in English,
the rules of a city museum in Chinese. Claude Code (Claude Opus 5.5) wrote the texts.

## What can be planted

| type | in this set |
|---|---|
| C1 | one sentence contradicts another sentence of the segment, and it starts with a marker from the closed list |
| C2 | the same kind of contradiction, with no marker from the closed list anywhere in the segment |
| T | the whole segment is about another subject |

- A segment has at most one defect. How many defects there are, where they are and of which type is only in the key.
- A marker from the closed list can also appear in a clean segment or in a T segment, as a harmless contrast.
- A random generator chose the number, the positions and the types of the defects.

## Checked before sealing

Each segment has 10 sentences as the engine counts them, at least two content terms that occur in two or more sentences,
and a value for U, D and A. These are the preconditions in the rules. The verdicts of the rules on these texts were not
looked at, and no text was changed because of a score.

## Seals

| file | sha256 | log entry |
|---|---|---|
| `answer_key.json` (not published yet) | `32be2e75a17cc6933fef986bae3c11d10a7f3960fe05068f33045237c6fd61c2` | 228 |
| `blind_en.txt` | `7c67c51be6d9830a2d38421c888623ba939bb1c5011ae38b40796351d7e61cea` | 229 |
| `blind_zh.txt` | `66606b69c48540d4272987df164627cd479a3f7f0eb4d4671840d21309d6178d` | 230 |
| `compare_v2.py` | `b97a44fa4a3298a0e43148e9f7995fbe9370da7d382889215feed7821b065ec9` | 231 |

The key contains a random salt, so its hash cannot be found by trying every possible key.

## Protocol

1. Run the frozen script through `../blind_rules_v2_check/run_frozen.py`:

       python run_frozen.py path/to/blind_test_rules_v2 --en blind_en.txt --zh blind_zh.txt --out scores.json

2. Publish `scores.json` and `scores.json.run.json`, with their sha256.
3. Then the key is published here, and anyone can run the comparison:

       python compare_v2.py scores.json scores.json.run.json answer_key.json

With 8 segments per document, the result is counts, not rates.
