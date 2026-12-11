# Exploratory length control for analysis C

This analysis ran after the confirmatory verdict was published. It is not part of the
pre-registration and does not change the NOT SHOWN verdict.

- length_control_C.py: curve-length correlation, length alone versus length plus curves on the frozen folds, curves with log length regressed out, length quintiles.
- check_length_control_C.py: a second code path (pandas, roc_auc_score, polyfit) that reproduces the first, plus Loop-Normal pairs whose lengths differ by at most 10 %, with a bootstrap that resamples Loop and Normal sessions separately.

Inputs: ../C_prefix.csv and ../labels_confirm.csv (the scripts expect ../confirm_run/ and ../swe_extract/). Each file has a transparency-log record next to it.
