# D56 night 2: the plan's open Gleason items (pre-registered readings)

Recorded before running in ASSUMPTIONS.md (D56). 15 pairs (3 folds × 5 seeds), final models, non-tie test patches. Rule: PASS = mean ≥ +1.0, higher in ≥ 12/15 pairs and in ≥ 2/3 fold means; WORSE = mean ≤ −1.0 with ≤ 3/15 higher. BA is primary; precision at 70% coverage is secondary.

## Means over runs

| config | what | n | bal acc | acc | soft Brier | prec@70% cov |
|---|---|---|---|---|---|---|
| hsrl_soft | HSRL, soft Stage II (Batch 3) | 15 | 76.228 | 79.423 | 0.120 | 88.832 |
| supported_linked | supported ordering, linked votes (D45/D55) | 15 | 77.709 | 80.356 | 0.120 | 91.298 |
| supported_counts | supported ordering, counts only (D45/D55) | 15 | 78.247 | 80.682 | 0.118 | 91.825 |
| supported_random_linked | control: same number of hinges, chosen at random | 15 | 76.945 | 79.901 | 0.120 | 90.447 |
| supported_conf_linked | control: same number of hinges, most extreme votes | 15 | 76.621 | 79.779 | 0.120 | 90.725 |
| agree_weighted | baseline: hinges weighted by vote agreement (plan §7) | 15 | 76.855 | 79.759 | 0.118 | 89.412 |
| inml | baseline: InML, Huai et al. 2018 (plan §7) | 15 | 78.020 | 80.697 | 0.117 | 91.754 |
| interval_linked | interval loss, linked votes (plan §3) | 15 | 77.270 | 80.500 | 0.120 | 91.491 |
| worstcase_counts | independent worst-case pair loss, counts only (plan §4) | 15 | 77.341 | 80.487 | 0.119 | 91.551 |
| joint_relax_counts | joint four-image loss, LP relaxation, counts only (plan §4) | 15 | 77.274 | 80.397 | 0.120 | 91.478 |

## R1. Is supported ordering's gain the certificate, or just fewer hinges? Credited only if it beats both controls.

| comparison | metric | mean | pairs | fold means | ci95 | verdict | judged |
|---|---|---|---|---|---|---|---|
| supported_linked − supported_random_linked | BA | 0.760 | 8/15 higher | +0.9 / +0.4 / +1.0 | [-0.51, +2.04] | no | yes |
| supported_linked − supported_random_linked | precision at 70% coverage | 0.850 | 11/15 higher | -0.2 / +2.5 / +0.3 | [+0.10, +1.60] | no | yes |
| supported_linked − supported_conf_linked | BA | 1.090 | 12/15 higher | +1.6 / +0.2 / +1.5 | [-0.24, +2.42] | PASS | yes |
| supported_linked − supported_conf_linked | precision at 70% coverage | 0.570 | 10/15 higher | -0.1 / +1.6 / +0.2 | [-0.01, +1.15] | no | yes |
| supported_random_linked − hsrl_soft | BA | 0.720 | 10/15 higher | +1.1 / +0.9 / +0.1 | [-0.58, +2.02] | no | reported |
| supported_random_linked − hsrl_soft | precision at 70% coverage | 1.620 | 14/15 higher | +2.5 / +2.4 / -0.0 | [+0.67, +2.56] | PASS | reported |
| supported_conf_linked − hsrl_soft | BA | 0.390 | 6/15 higher | +0.4 / +1.1 / -0.3 | [-0.85, +1.64] | no | reported |
| supported_conf_linked − hsrl_soft | precision at 70% coverage | 1.890 | 13/15 higher | +2.3 / +3.3 / +0.0 | [+0.95, +2.84] | PASS | reported |

## R2. The plan's §7 baselines. A vote-aware loss is credited 'beyond the baselines' only if it beats both.

| comparison | metric | mean | pairs | fold means | ci95 | verdict | judged |
|---|---|---|---|---|---|---|---|
| agree_weighted − hsrl_soft | BA | 0.630 | 9/15 higher | +0.7 / +0.5 / +0.7 | [-0.19, +1.45] | no | yes |
| agree_weighted − hsrl_soft | precision at 70% coverage | 0.580 | 12/15 higher | +0.7 / +0.8 / +0.3 | [+0.11, +1.05] | no | yes |
| inml − hsrl_soft | BA | 1.790 | 11/15 higher | +2.2 / +3.3 / -0.1 | [+0.32, +3.26] | no | yes |
| inml − hsrl_soft | precision at 70% coverage | 2.920 | 14/15 higher | +2.9 / +5.8 / +0.1 | [+1.47, +4.37] | PASS | yes |
| supported_linked − agree_weighted | BA | 0.850 | 9/15 higher | +1.3 / +0.8 / +0.4 | [-0.51, +2.22] | no | yes |
| supported_linked − agree_weighted | precision at 70% coverage | 1.890 | 13/15 higher | +1.6 / +4.2 / -0.1 | [+0.78, +2.99] | PASS | yes |
| supported_linked − inml | BA | -0.310 | 8/15 higher | -0.3 / -2.0 / +1.3 | [-1.70, +1.08] | no | yes |
| supported_linked − inml | precision at 70% coverage | -0.460 | 7/15 higher | -0.6 / -0.9 / +0.1 | [-1.08, +0.17] | no | yes |
| supported_counts − agree_weighted | BA | 1.390 | 11/15 higher | +2.0 / +3.1 / -1.0 | [+0.02, +2.77] | no | reported |
| supported_counts − agree_weighted | precision at 70% coverage | 2.410 | 12/15 higher | +1.8 / +5.4 / +0.0 | [+1.02, +3.80] | PASS | reported |
| supported_counts − inml | BA | 0.230 | 7/15 higher | +0.4 / +0.3 / -0.1 | [-0.87, +1.33] | no | reported |
| supported_counts − inml | precision at 70% coverage | 0.070 | 10/15 higher | -0.4 / +0.4 / +0.2 | [-0.38, +0.52] | no | reported |

## R3. Interval loss (plan §3).

| comparison | metric | mean | pairs | fold means | ci95 | verdict | judged |
|---|---|---|---|---|---|---|---|
| interval_linked − hsrl_soft | BA | 1.040 | 10/15 higher | +1.0 / +2.7 / -0.5 | [-0.51, +2.60] | no | yes |
| interval_linked − hsrl_soft | precision at 70% coverage | 2.660 | 12/15 higher | +2.2 / +5.9 / -0.2 | [+1.10, +4.22] | PASS | yes |
| interval_linked − agree_weighted | BA | 0.410 | 10/15 higher | +0.3 / +2.2 / -1.3 | [-1.14, +1.97] | no | yes |
| interval_linked − agree_weighted | precision at 70% coverage | 2.080 | 11/15 higher | +1.6 / +5.1 / -0.5 | [+0.68, +3.48] | no | yes |
| interval_linked − inml | BA | -0.750 | 4/15 higher | -1.3 / -0.6 / -0.4 | [-1.72, +0.22] | no | yes |
| interval_linked − inml | precision at 70% coverage | -0.260 | 4/15 higher | -0.6 / +0.1 / -0.3 | [-0.65, +0.12] | no | yes |
| interval_linked − supported_linked | BA | -0.440 | 7/15 higher | -1.0 / +1.4 / -1.7 | [-1.86, +0.98] | no | reported |
| interval_linked − supported_linked | precision at 70% coverage | 0.190 | 6/15 higher | +0.0 / +1.0 / -0.4 | [-0.44, +0.83] | no | reported |

## R4. Does joint compatibility matter (plan §4)? Credited only if joint beats the independent worst case.

| comparison | metric | mean | pairs | fold means | ci95 | verdict | judged |
|---|---|---|---|---|---|---|---|
| joint_relax_counts − worstcase_counts | BA | -0.070 | 8/15 higher | +0.7 / -0.4 / -0.5 | [-0.94, +0.81] | no | yes |
| joint_relax_counts − worstcase_counts | precision at 70% coverage | -0.070 | 5/15 higher | +0.1 / -0.2 / -0.1 | [-0.36, +0.21] | no | yes |
| worstcase_counts − hsrl_soft | BA | 1.110 | 10/15 higher | +1.0 / +2.7 / -0.3 | [-0.17, +2.40] | no | reported |
| worstcase_counts − hsrl_soft | precision at 70% coverage | 2.720 | 11/15 higher | +2.3 / +6.2 / -0.3 | [+1.09, +4.35] | no | reported |
| joint_relax_counts − hsrl_soft | BA | 1.050 | 11/15 higher | +1.7 / +2.3 / -0.8 | [-0.43, +2.53] | no | reported |
| joint_relax_counts − hsrl_soft | precision at 70% coverage | 2.650 | 11/15 higher | +2.4 / +5.9 / -0.4 | [+1.05, +4.24] | no | reported |

## Readings (BA, judged rows)

- R1: supported_linked − supported_random_linked no; supported_linked − supported_conf_linked PASS
- R2: agree_weighted − hsrl_soft no; inml − hsrl_soft no; supported_linked − agree_weighted no; supported_linked − inml no
- R3: interval_linked − hsrl_soft no; interval_linked − agree_weighted no; interval_linked − inml no
- R4: joint_relax_counts − worstcase_counts no
