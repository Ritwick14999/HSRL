# D54: frozen foundation-model features on 100 MHIST draws (exploratory pilot)

Official test set, one seed per draw. Bal acc, split-vote and unanimous accuracy in points. Paired by draw.

## Means over draws

| features | method | draws | bal acc | split-vote acc | unanimous acc | Brier | AUROC |
|---|---|---|---|---|---|---|---|
| phikon | probe_hard | 100 | 69.092 | 63.556 | 76.839 | 0.284 | 75.413 |
| phikon | probe_soft | 100 | 66.094 | 62.154 | 75.604 | 0.255 | 72.536 |
| phikon | hsrl_t13 | 100 | 69.484 | 68.774 | 79.275 | 0.254 | 78.823 |
| phikon | interval_counts_only | 100 | 71.881 | 69.471 | 82.839 | 0.235 | 80.150 |
| phikon | worstcase_counts_only | 100 | 71.702 | 69.237 | 82.603 | 0.236 | 79.359 |
| imagenet | probe_hard | 100 | 71.973 | 66.000 | 78.966 | 0.266 | 79.733 |
| imagenet | probe_soft | 100 | 68.536 | 64.048 | 76.592 | 0.253 | 75.146 |
| imagenet | hsrl_t13 | 100 | 71.630 | 71.080 | 79.628 | 0.238 | 80.180 |
| imagenet | interval_counts_only | 100 | 73.414 | 71.609 | 82.427 | 0.225 | 81.450 |
| imagenet | worstcase_counts_only | 100 | 73.645 | 71.636 | 82.745 | 0.221 | 81.548 |

## Phikon − ImageNet features, same head, paired by draw

| method | bal acc: mean | bal acc: ci95 | bal acc: draws higher | split acc: mean | split acc: ci95 | split acc: draws higher |
|---|---|---|---|---|---|---|
| probe_hard | -2.880 | [-3.45, -2.32] | 16/100 | -2.440 | [-3.08, -1.81] | 23/100 |
| probe_soft | -2.440 | [-3.13, -1.76] | 26/100 | -1.890 | [-2.63, -1.16] | 29/100 |
| hsrl_t13 | -2.150 | [-2.91, -1.38] | 27/100 | -2.310 | [-2.91, -1.70] | 25/100 |
| interval_counts_only | -1.530 | [-2.10, -0.96] | 28/100 | -2.140 | [-2.67, -1.60] | 17/100 |
| worstcase_counts_only | -1.940 | [-2.55, -1.34] | 25/100 | -2.400 | [-2.97, -1.82] | 20/100 |

## phikon: heads vs probes (balanced accuracy), paired by draw

| comparison | mean | ci95 | draws higher |
|---|---|---|---|
| hsrl_t13 − probe_soft | 3.390 | [+2.67, +4.11] | 82/100 |
| interval_counts_only − probe_soft | 5.790 | [+5.28, +6.29] | 100/100 |
| worstcase_counts_only − probe_soft | 5.610 | [+5.16, +6.06] | 100/100 |
| hsrl_t13 − probe_hard | 0.390 | [-0.15, +0.94] | 56/100 |
| interval_counts_only − probe_hard | 2.790 | [+2.33, +3.25] | 94/100 |
| worstcase_counts_only − probe_hard | 2.610 | [+2.10, +3.12] | 82/100 |
| probe_soft − probe_hard | -3.000 | [-3.59, -2.41] | 17/100 |

### phikon: the pilot's pre-registered criterion (from its report.md)

| method | bal acc criterion | split acc criterion | SUCCESS |
|---|---|---|---|
| interval_counts_only | False | False | False |
| worstcase_counts_only | False | False | False |

## imagenet: heads vs probes (balanced accuracy), paired by draw

| comparison | mean | ci95 | draws higher |
|---|---|---|---|
| hsrl_t13 − probe_soft | 3.090 | [+2.46, +3.73] | 83/100 |
| interval_counts_only − probe_soft | 4.880 | [+4.45, +5.30] | 98/100 |
| worstcase_counts_only − probe_soft | 5.110 | [+4.69, +5.52] | 100/100 |
| hsrl_t13 − probe_hard | -0.340 | [-0.84, +0.15] | 59/100 |
| interval_counts_only − probe_hard | 1.440 | [+1.06, +1.82] | 76/100 |
| worstcase_counts_only − probe_hard | 1.670 | [+1.30, +2.04] | 82/100 |
| probe_soft − probe_hard | -3.440 | [-3.93, -2.94] | 7/100 |

### imagenet: the pilot's pre-registered criterion (from its report.md)

| method | bal acc criterion | split acc criterion | SUCCESS |
|---|---|---|---|
| interval_counts_only | False | False | False |
| worstcase_counts_only | False | False | False |
