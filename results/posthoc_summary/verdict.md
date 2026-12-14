# D58 additional analysis (no training; not part of the professor's plan): pre-registered readings

Recorded before running in ASSUMPTIONS.md (D58). Thresholds and temperatures chosen on validation only; test labels and votes used only to score. Runs without TTA predictions show as 'incomplete'.

## Mean over draws (official split: 10 draws; *_rs: paper-like protocol, 5 draws)

plain = saved predictions, threshold 0.5; pass = first view of the TTA pass (the baseline for TTA); tta = 8-view average; thr = validation-chosen threshold; ttathr = both; temp = validation-fitted temperature.

| method | plain_bal | pass_bal | tta_bal | thr_bal | ttathr_bal | plain_acc | tta_acc | plain_soft_brier | temp_soft_brier | plain_ssa_rate | thr_ssa_rate | thr | T |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixmatch_plus | 79.698 | 79.698 | 79.782 | 79.206 | 79.666 | 81.730 | 81.822 | 0.109 | 0.064 | 34.463 | 35.056 | 0.474 | 4.068 |
| fixmatch | 78.264 | 78.264 | 78.132 | 79.274 | 79.697 | 80.993 | 81.075 | 0.119 | 0.069 | 32.190 | 36.970 | 0.278 | 4.369 |
| hsrl_soft | 76.798 | 76.798 | 78.380 | 76.501 | 78.719 | 77.206 | 78.669 | 0.088 | 0.082 | 41.402 | 47.666 | 0.413 | 1.264 |
| hsrl | 74.726 | 74.721 | 75.730 | 76.263 | 77.999 | 77.533 | 78.618 | 0.109 | 0.082 | 32.825 | 45.384 | 0.217 | 1.912 |
| supervised_soft | 76.194 | 76.180 | 78.121 | 76.604 | 78.120 | 78.291 | 80.235 | 0.068 | 0.077 | 35.138 | 42.426 | 0.441 | 0.642 |
| interval | 77.960 | 77.946 | 78.835 | 78.077 | 78.731 | 78.782 | 79.529 | 0.088 | 0.078 | 39.519 | 46.315 | 0.381 | 1.362 |
| fixmatch_plus_rs | 83.945 | 83.945 | 83.989 | 83.820 | 83.877 | 86.428 | 86.633 | 0.087 | 0.053 | 30.706 | 34.657 | 0.178 | 3.478 |
| fixmatch_rs | 81.949 | 81.949 | 82.961 | 82.822 | 83.312 | 85.384 | 86.264 | 0.094 | 0.056 | 28.884 | 33.941 | 0.128 | 3.851 |
| hsrl_rs | 80.117 | 80.117 | 81.272 | 81.490 | 82.995 | 83.767 | 84.770 | 0.083 | 0.061 | 28.987 | 36.029 | 0.292 | 1.998 |
| ensemble | 79.987 | nan | nan | nan | nan | 81.986 | nan | 0.079 | nan | 34.514 | nan | nan | nan |

## Pre-registered readings (PASS = mean ≥ +1.0 and ≥ 8/10, or ≥ 4/5 on the paper-like protocol)

| reading | draws | mean | higher | ci95 | verdict |
|---|---|---|---|---|---|
| P1 TTA − plain, BA | 0–9 | 0.080 | 6/10 | [-0.43, +0.59] | no |
| P2 val threshold − plain, BA | 0–9 | -0.490 | 6/10 | [-2.05, +1.07] | no |
| P3 TTA + threshold − plain, BA | 0–9 | -0.030 | 6/10 | [-1.01, +0.95] | no |
| P4 ensemble − FixMatch+, BA | 0–9 | 0.290 | 6/10 | [-0.84, +1.42] | no |
| P5 paper-like TTA − plain, accuracy | 0–4 | 0.200 | 2/5 | [-0.44, +0.85] | no |
| P5 paper-like TTA − plain, BA | 0–4 | 0.040 | 2/5 | [-0.69, +0.77] | no |

Paper-like FixMatch+ with TTA: mean accuracy 86.63% (draws 85.67–88.02; 3/5 above 86.18); the paper's test set is not ours, so this is descriptive.

## D1: test images by how the 7 pathologists split (official split, mean over draws)

Accuracy against the majority, and the model's mean confidence in its own answer. A 4–3 image is one the pathologists themselves split on (4/7 = 57% agreement).

| method | accuracy 4-3 | accuracy 5-2 | accuracy 6-1 | accuracy 7-0 | confidence 4-3 | confidence 5-2 | confidence 6-1 | confidence 7-0 |
|---|---|---|---|---|---|---|---|---|
| fixmatch | 61.0 | 76.0 | 85.9 | 89.4 | 93.0 | 94.0 | 95.6 | 96.8 |
| fixmatch_plus | 61.0 | 76.1 | 87.0 | 90.5 | 91.8 | 93.1 | 95.4 | 96.5 |
| hsrl | 58.4 | 71.1 | 82.9 | 85.9 | 85.1 | 87.1 | 90.2 | 91.4 |
| hsrl_soft | 56.4 | 69.6 | 81.8 | 87.8 | 78.5 | 79.7 | 83.7 | 85.7 |
| interval | 56.1 | 72.4 | 83.8 | 89.3 | 81.2 | 82.5 | 86.5 | 88.5 |
| supervised_soft | 56.5 | 72.5 | 83.7 | 87.6 | 66.4 | 68.7 | 74.9 | 78.7 |
