# Note: per-turn curves restart their prefix

`trajectory_v3_ultra.py` (traceai-udah-scorer-poc, upstream/main 4af8841) scores each turn from its own
prefix. `iter_case_rows` scores the turn's user text plus a growing slice of that turn's reply, and the next
turn starts from zero.

Behavioural check: on a two-turn case with `char_step` 10, 6 of the 12 texts passed to `score_text`
belong to turn 2, and 0 of those 6 contain turn 1's reply. The 6 turn-1 texts all contain it.

So the saw-tooth shape of a per-turn U/D/A/H curve across a session comes from this restart. It is a
property of the measurement, not of the text. A curve across a whole session needs the session scored as
one growing text, as `prefix_session.py` does.

Agreed in EDRN #2 (luoxuejian000/edrn-dmrg-verification#2), comment 7570675482.
