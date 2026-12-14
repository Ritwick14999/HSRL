# D55 night 1: pre-registered readings

Recorded before running in ASSUMPTIONS.md (D55). Final models; votes of test and unlabelled images are used for evaluation only. Runs not yet finished show as 'incomplete'.

## A. MHIST, paper-like protocol (random split, 10% of all images labelled), draws 0–4

| config | what | n | acc | acc − paper HSRL | bal acc | macro F1 | soft Brier |
|---|---|---|---|---|---|---|---|
| supervised_rs | supervised, hard labels | 5 | 83.889 | -2.291 | 81.777 | 81.476 | 0.094 |
| supervised_soft_rs | supervised, soft labels | 5 | 83.992 | -2.188 | 81.004 | 81.258 | 0.047 |
| hsrl_rs | HSRL, paper settings (D48) | 5 | 83.767 | -2.413 | 80.117 | 80.768 | 0.083 |
| hsrl_soft_rs | HSRL, soft Stage II | 5 | 83.685 | -2.495 | 81.186 | 81.130 | 0.065 |
| supported_rs | supported ordering (plan §3) | 5 | 84.360 | -1.820 | 81.555 | 81.667 | 0.067 |
| interval_rs | interval loss (plan §3) | 5 | 83.603 | -2.577 | 81.886 | 81.293 | 0.064 |
| fixmatch_rs | FixMatch, our backbone | 5 | 85.384 | -0.796 | 81.949 | 82.636 | 0.094 |

Paper HSRL accuracy: 86.18. Our test sets are random-split test sets (D43/D48), not the paper's (unknown), so the 'acc − paper' column is descriptive, not a test.

Rule: mean ≥ +1.0 and higher in ≥ 4/5 draws, judged on BA and on accuracy separately.

| comparison | BA mean | BA draws | BA ci95 | BA verdict | acc mean | acc draws | acc ci95 | acc verdict |
|---|---|---|---|---|---|---|---|---|
| supported_rs − hsrl_soft_rs | 0.370 | 3/5 higher | [-2.39, +3.13] | no | 0.680 | 3/5 higher | [-0.67, +2.02] | no |
| interval_rs − hsrl_soft_rs | 0.700 | 3/5 higher | [-0.74, +2.14] | no | -0.080 | 1/5 higher | [-1.44, +1.28] | no |
| supported_rs − hsrl_rs | 1.440 | 4/5 higher | [-1.17, +4.05] | PASS | 0.590 | 4/5 higher | [-0.47, +1.66] | no |
| interval_rs − hsrl_rs | 1.770 | 5/5 higher | [+0.58, +2.95] | PASS | -0.160 | 1/5 higher | [-1.57, +1.25] | no |
| supported_rs − supervised_soft_rs | 0.550 | 3/5 higher | [-2.89, +3.99] | no | 0.370 | 2/5 higher | [-1.48, +2.22] | no |
| interval_rs − supervised_soft_rs | 0.880 | 3/5 higher | [-1.30, +3.06] | no | -0.390 | 2/5 higher | [-2.04, +1.27] | no |
| fixmatch_rs − hsrl_rs | 1.830 | 5/5 higher | [+0.76, +2.90] | PASS | 1.620 | 5/5 higher | [-0.21, +3.44] | PASS |
| fixmatch_rs − supervised_rs | 0.170 | 2/5 higher | [-1.68, +2.02] | no | 1.490 | 5/5 higher | [-0.22, +3.21] | PASS |

## Gleason runs: means

Non-tie test patches of each fold's held-out slides; precision at 70% coverage = pseudo-label precision of the Stage II model on the top 70% of the unlabelled pool (hidden labels).

| config | what | n | bal acc | acc | soft Brier | prec@70% cov |
|---|---|---|---|---|---|---|
| hsrl_soft | HSRL, soft Stage II (Batch 3) | 15 | 76.228 | 79.423 | 0.120 | 88.832 |
| supported_linked | supported ordering, real reader links | 15 | 77.709 | 80.356 | 0.120 | 91.298 |
| supported_permuted | supported ordering, shuffled reader links | 15 | 77.511 | 80.331 | 0.120 | 91.520 |
| supported_counts | supported ordering, counts only | 15 | 78.247 | 80.682 | 0.118 | 91.825 |
| drop_contradicted_linked | HSRL hinges minus those the linked votes prove false | 15 | 77.412 | 80.189 | 0.118 | 90.209 |
| drop_random_linked | control: the same number of hinges dropped at random | 15 | 76.805 | 79.754 | 0.119 | 89.718 |

## B. Does reader linkage matter? (15 pairs)

Linkage rows: mean ≥ +1.0, higher in ≥ 12/15 pairs and in all 3 fold means; 'no effect ≥ 1 point' if the 95% CI lies inside ±1.0. Rows against hsrl_soft: mean ≥ +1.0, ≥ 12/15 pairs, ≥ 2/3 fold means.

| comparison | metric | mean | pairs | fold means | ci95 | verdict |
|---|---|---|---|---|---|---|
| supported_linked − supported_permuted | BA | 0.200 | 7/15 higher | +0.9 / -1.0 / +0.7 | [-1.02, +1.42] | no |
| supported_linked − supported_counts | BA | -0.540 | 7/15 higher | -0.7 / -2.3 / +1.4 | [-2.06, +0.99] | no |
| supported_permuted − supported_counts | BA | -0.740 | 6/15 higher | -1.6 / -1.3 / +0.7 | [-1.64, +0.16] | no |
| supported_linked − hsrl_soft | BA | 1.480 | 11/15 higher | +2.0 / +1.3 / +1.2 | [+0.34, +2.62] | no |
| supported_permuted − hsrl_soft | BA | 1.280 | 12/15 higher | +1.0 / +2.3 / +0.5 | [+0.05, +2.52] | PASS |
| supported_counts − hsrl_soft | BA | 2.020 | 12/15 higher | +2.7 / +3.6 / -0.2 | [+0.50, +3.54] | PASS |

## C. Removing the contradicted constraints with real reader links (plan §6)

Primary: precision at 70% coverage, credited only if it beats both hsrl_soft and the random control (mean ≥ +1.0, ≥ 12/15 pairs, ≥ 2/3 fold means). BA by the same rule alongside.

| comparison | metric | mean | pairs | fold means | ci95 | verdict |
|---|---|---|---|---|---|---|
| drop_contradicted_linked − hsrl_soft | precision at 70% coverage | 1.380 | 13/15 higher | +2.1 / +1.9 / +0.1 | [+0.77, +1.99] | PASS |
| drop_contradicted_linked − drop_random_linked | precision at 70% coverage | 0.490 | 11/15 higher | +0.6 / +0.9 / -0.0 | [+0.16, +0.82] | no |
| drop_contradicted_linked − hsrl_soft | BA | 1.180 | 11/15 higher | +2.7 / +0.5 / +0.3 | [+0.01, +2.36] | no |
| drop_contradicted_linked − drop_random_linked | BA | 0.610 | 7/15 higher | +2.5 / -0.2 / -0.5 | [-0.55, +1.77] | no |
| drop_contradicted_linked − supported_linked | BA | -0.300 | 8/15 higher | +0.8 / -0.8 / -0.9 | [-1.29, +0.70] | no |
| drop_contradicted_linked − supported_linked | precision at 70% coverage | -1.090 | 5/15 higher | -0.1 / -3.0 / -0.1 | [-1.96, -0.22] | no |

**Reading C:** not credited.
