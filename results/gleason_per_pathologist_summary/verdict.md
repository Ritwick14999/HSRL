# D52: reader models on Gleason, real vs shuffled reader identities (pre-registered readings)

Non-tie test patches of each fold's held-out slides; 15 pairs (3 folds × 5 seeds). BA = balanced accuracy (points). SB = soft Brier against the G4/5 vote share. RLL = per-reader log loss against each pathologist's own test vote (test votes: evaluation only). Rules (ASSUMPTIONS.md D52): BA PASS = mean ≥ +1.0, higher in ≥ 12/15 pairs and in ≥ 2/3 fold means; SB BETTER = mean ≤ −0.010 and lower in ≥ 12/15; RLL BETTER = lower in ≥ 12/15 and in all 3 fold means.

## Means over runs

| config | what | n | bal acc | acc | acc split | acc unanimous | AUROC | Brier | soft Brier | per-reader log loss |
|---|---|---|---|---|---|---|---|---|---|---|
| supervised | supervised, hard majority labels | 15 | 78.079 | 79.316 | 66.207 | 84.586 | 0.865 | 0.171 | 0.138 | 0.968 |
| supervised_soft | supervised, soft labels (all tied) | 15 | 78.141 | 79.930 | 65.474 | 85.716 | 0.873 | 0.142 | 0.103 | 0.541 |
| rh_heads_linked | one head per pathologist, real identities | 15 | 78.732 | 80.239 | 66.768 | 85.647 | 0.874 | 0.143 | 0.106 | 0.661 |
| rh_heads_permuted | one head per pathologist, shuffled identities | 15 | 78.608 | 80.077 | 66.700 | 85.439 | 0.872 | 0.142 | 0.104 | 0.709 |
| rh_bias_linked | shared output + per-pathologist scale, bias, real identities | 15 | 78.764 | 79.978 | 66.138 | 85.527 | 0.876 | 0.143 | 0.105 | 0.602 |
| rh_bias_permuted | shared output + per-pathologist scale, bias, shuffled identities | 15 | 78.168 | 79.878 | 65.332 | 85.702 | 0.873 | 0.143 | 0.103 | 0.558 |

## R1 reader models vs soft-label training (all pathologists tied)

| comparison | BA mean | BA | BA ci95 | BA verdict | SB mean | SB | SB verdict | RLL mean | RLL | RLL verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| rh_heads_linked − supervised_soft | 0.590 | 12/15 higher; folds +1.1 / +0.7 / -0.1 | [+0.09, +1.09] | no | 0.003 | 5/15 lower | no | 0.120 | 0/15 lower; folds +0.107 / +0.111 / +0.142 | no |
| rh_bias_linked − supervised_soft | 0.620 | 9/15 higher; folds +0.4 / +1.7 / -0.2 | [+0.02, +1.22] | no | 0.002 | 6/15 lower | no | 0.060 | 0/15 lower; folds +0.066 / +0.040 / +0.075 | no |
| rh_heads_linked − supervised | 0.650 | 12/15 higher; folds +1.5 / +0.8 / -0.4 | [-0.05, +1.35] | no | -0.033 | 15/15 lower | BETTER | -0.307 | 15/15 lower; folds -0.336 / -0.267 / -0.317 | BETTER |

**Reading:** rh_heads_linked − supervised_soft: BA no, SB no; rh_bias_linked − supervised_soft: BA no, SB no; rh_heads_linked − supervised: BA no, SB BETTER. A reader model beats soft-label training only with a BA PASS.

## R2 does reader identity matter? (real vs shuffled identities, same model)

| comparison | BA mean | BA | BA ci95 | BA verdict | SB mean | SB | SB verdict | RLL mean | RLL | RLL verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| rh_heads_linked − rh_heads_permuted | 0.120 | 8/15 higher; folds -0.0 / +0.5 / -0.1 | [-0.34, +0.59] | no | 0.002 | 5/15 lower | no | -0.048 | 15/15 lower; folds -0.023 / -0.062 / -0.058 | BETTER |
| rh_bias_linked − rh_bias_permuted | 0.600 | 14/15 higher; folds +0.5 / +0.9 / +0.4 | [+0.38, +0.81] | no | 0.002 | 4/15 lower | no | 0.043 | 0/15 lower; folds +0.033 / +0.043 / +0.055 | no |

**Reading:** rh_heads_linked − rh_heads_permuted: BA no, RLL BETTER; rh_bias_linked − rh_bias_permuted: BA no, RLL no. Linkage helps diagnosis only with a BA PASS; it helps predict individual pathologists only with RLL BETTER.

## R3 shuffled identities vs the tied model (does the extra capacity alone matter?)

| comparison | BA mean | BA | BA ci95 | BA verdict | SB mean | SB | SB verdict | RLL mean | RLL | RLL verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| rh_heads_permuted − supervised_soft | 0.470 | 10/15 higher; folds +1.1 / +0.3 / -0.0 | [-0.02, +0.95] | no | 0.001 | 6/15 lower | no | 0.167 | 0/15 lower; folds +0.130 / +0.172 / +0.200 | no |
| rh_bias_permuted − supervised_soft | 0.030 | 7/15 higher; folds -0.1 / +0.8 / -0.5 | [-0.53, +0.58] | no | -0.000 | 8/15 lower | no | 0.017 | 4/15 lower; folds +0.033 / -0.003 / +0.020 | no |

**Reading:** rh_heads_permuted − supervised_soft: BA no, SB no; rh_bias_permuted − supervised_soft: BA no, SB no.

## R4 learned per-pathologist bias (bias models; mean over 15 runs)

Expected before running: with real identities Map1 (r1) gets the largest G4/5 bias (§8: Map1 grades up), and with shuffled identities the biases move together.

| reader | rh_bias_linked | rh_bias_permuted |
|---|---|---|
| r1 | 1.637 | 0.395 |
| r2 | 0.667 | 0.455 |
| r3 | 0.170 | 0.316 |
| r4 | 0.016 | 0.432 |
| r5 | -0.437 | 0.346 |
| r6 | -0.469 | 0.416 |

| cfg | reader | bias | bias_sd | scale | votes |
|---|---|---|---|---|---|
| rh_bias_linked | r1 | 1.637 | 0.035 | 0.821 | 453.667 |
| rh_bias_linked | r2 | 0.667 | 0.558 | 2.731 | 93.333 |
| rh_bias_linked | r3 | 0.170 | 0.290 | 2.286 | 398.000 |
| rh_bias_linked | r4 | 0.016 | 0.093 | 1.608 | 435.000 |
| rh_bias_linked | r5 | -0.437 | 0.205 | 2.459 | 470.333 |
| rh_bias_linked | r6 | -0.469 | 0.489 | 2.100 | 126.333 |
| rh_bias_permuted | r1 | 0.395 | 0.186 | 1.741 | 453.667 |
| rh_bias_permuted | r2 | 0.455 | 0.418 | 1.606 | 93.333 |
| rh_bias_permuted | r3 | 0.316 | 0.186 | 1.859 | 398.000 |
| rh_bias_permuted | r4 | 0.432 | 0.206 | 1.843 | 435.000 |
| rh_bias_permuted | r5 | 0.346 | 0.183 | 1.997 | 470.333 |
| rh_bias_permuted | r6 | 0.416 | 0.374 | 1.732 | 126.333 |

## Per-reader log loss by pathologist (mean over runs; lower = predicts that pathologist's votes better)

| config | r1 | r2 | r3 | r4 | r5 | r6 |
|---|---|---|---|---|---|---|
| supervised | 1.2411 | 0.6125 | 0.8606 | 1.0152 | 0.8356 | 0.9505 |
| supervised_soft | 0.5893 | 0.3650 | 0.5168 | 0.5718 | 0.5178 | 0.5675 |
| rh_heads_linked | 0.7026 | 0.3981 | 0.6483 | 0.7307 | 0.6293 | 0.6365 |
| rh_heads_permuted | 0.8597 | 0.3924 | 0.6427 | 0.7520 | 0.6668 | 0.6205 |
| rh_bias_linked | 0.4914 | 0.4889 | 0.6762 | 0.6323 | 0.6218 | 0.6845 |
| rh_bias_permuted | 0.5870 | 0.3704 | 0.5402 | 0.5994 | 0.5385 | 0.5858 |
