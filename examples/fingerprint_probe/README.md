# Can the U/D/A output fingerprint a document?

`fingerprint_probe.py` makes one edit at a time to `../blind_test_v4/blind_en.txt`. It then scores
the original and the edit with `measure_text(extended=True)` and compares U, D and A at full float
precision, together with the sha256 of the text.

    python fingerprint_probe.py ../blind_test_v4/blind_en.txt

Result (`fingerprint_probe.json`):

| edit | meaning changed | U, D, A changed | sha256 changed |
|---|---|---|---|
| "is returned to" to "is retained by" | yes | no | yes |
| "two-year warranty" to "ten-year warranty" | yes | no | yes |
| "never asks for a password" to "always asks for a password" | yes | yes (D) | yes |
| "does not sell" to "does now sell" | yes | no | yes |
| "within five business days" to "within nine business days" | yes | yes (U) | yes |
| one extra space | no | yes (D) | yes |

Three of the five edits that change the meaning leave U, D and A identical. The one edit that
changes nothing in the meaning moves D. For proving that a text did not change, a cryptographic
hash with a trusted timestamp detects every edit here; the U/D/A output does not.
