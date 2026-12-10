#!/bin/bash
# Confirmatory 200+200, scored once with three analyses. Labels entry 168, traces entry 169.
set -u
B=/c/Users/Danculus/agora/agora_output/collab/futureagi_udah/positive_control
P=/c/Users/Danculus/_udah_poc_pr
X=$B/swe_extract; R=$B/confirm_run; S4=$B/freeze_1209/score_4curve.py
export PYTHONPATH=$P/udah-scorer/src PYTHONIOENCODING=utf-8
cd $R
echo "[$(date +%T)] start A (adapter) and B (all spans) in parallel"
( python -m udah_scorer.traceai $X/traces_confirm.json --out $R/A_turn_scores.csv > A.log 2>&1; echo "A exit $?" >> A.log ) &
( python $X/score_all_spans.py score $X/traces_confirm.json $R/B_all_spans.csv > B.log 2>&1; echo "B exit $?" >> B.log ) &
wait
echo "[$(date +%T)] A,B done"; tail -2 A.log B.log
python $X/score_all_spans.py check $X/traces_confirm.json $R/A_turn_scores.csv $R/B_all_spans.csv > B_check.log 2>&1; echo "B check exit $?" >> B_check.log; tail -3 B_check.log
mkdir -p A_out B_out C_out
(cd A_out && python $S4 ../A_turn_scores.csv $X/labels_confirm.csv > report.txt 2>&1; echo "exit $?" >> report.txt)
(cd B_out && python $S4 ../B_all_spans.csv $X/labels_confirm.csv > report.txt 2>&1; echo "exit $?" >> report.txt)
echo "[$(date +%T)] start C (prefix, 4 workers)"
python $B/prefix_session/prefix_session.py $X/traces_confirm.json $R/C_prefix.csv --char-step 500 --workers 4 > C.log 2>&1; echo "C exit $?" >> C.log
(cd C_out && python $S4 ../C_prefix.csv $X/labels_confirm.csv > report.txt 2>&1; echo "exit $?" >> report.txt)
echo "[$(date +%T)] ALL DONE"
