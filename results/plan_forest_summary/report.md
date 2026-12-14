# Post-hoc views of the professor's plan (D60 part A; no training, plan runs only)

Chosen after the results were known, for the final presentation. Descriptive: the pre-registered verdicts are those of D45–D56. Balanced accuracy in points. CI = 95% t-interval over draws or runs (optimistic: MHIST draws share one test set; Gleason runs share 3 test-slide sets). p = two-sided exact sign test on the paired differences (ties dropped). No FixMatch, FixMatch+ or VoteMatch number is read here.

## A1. The plan's losses vs HSRL in every setting

| setting | method | baseline | method | baseline | Δ | 95% CI | higher | p |
|---|---|---|---|---|---|---|---|---|
| MHIST, official split (10 draws) | supported | HSRL, soft Stage II (plan's matched baseline) | 77.82 | 76.80 | +1.02 | [-0.23, +2.27] | 7/10 | 0.344 |
| MHIST, official split (10 draws) | supported | HSRL, paper settings | 77.82 | 74.73 | +3.09 | [+1.19, +4.99] | 10/10 | 0.002 |
| MHIST, official split (10 draws) | interval | HSRL, soft Stage II (plan's matched baseline) | 77.96 | 76.80 | +1.16 | [-0.27, +2.59] | 6/10 | 0.754 |
| MHIST, official split (10 draws) | interval | HSRL, paper settings | 77.96 | 74.73 | +3.23 | [+1.49, +4.97] | 10/10 | 0.002 |
| MHIST, paper-like protocol (5 draws) | supported | HSRL, soft Stage II (plan's matched baseline) | 81.56 | 81.19 | +0.37 | [-2.39, +3.13] | 3/5 | 1.000 |
| MHIST, paper-like protocol (5 draws) | supported | HSRL, paper settings | 81.56 | 80.12 | +1.44 | [-1.17, +4.05] | 4/5 | 0.375 |
| MHIST, paper-like protocol (5 draws) | interval | HSRL, soft Stage II (plan's matched baseline) | 81.89 | 81.19 | +0.70 | [-0.74, +2.14] | 3/5 | 1.000 |
| MHIST, paper-like protocol (5 draws) | interval | HSRL, paper settings | 81.89 | 80.12 | +1.77 | [+0.58, +2.95] | 5/5 | 0.062 |
| Gleason2019 (15 runs) | supported | HSRL, soft Stage II (plan's matched baseline) | 77.71 | 76.23 | +1.48 | [+0.34, +2.62] | 11/15 | 0.118 |
| Gleason2019 (15 runs) | supported | HSRL, paper settings | 77.71 | 77.33 | +0.38 | [-0.73, +1.49] | 9/15 | 0.607 |
| Gleason2019 (15 runs) | interval | HSRL, soft Stage II (plan's matched baseline) | 77.27 | 76.23 | +1.04 | [-0.51, +2.60] | 10/15 | 0.302 |
| Gleason2019 (15 runs) | interval | HSRL, paper settings | 77.27 | 77.33 | -0.06 | [-1.33, +1.21] | 6/15 | 0.607 |

Against the plan's matched baseline, 6 of 6 estimates are positive (range +0.37 to +1.48).

## A2. Sign tests for the plan comparisons quoted in the deck

| comparison | metric | where | Δ | higher | p |
|---|---|---|---|---|---|
| supported - supervised_soft | balanced accuracy | MHIST official, 10 draws | +1.62 | 9/10 | 0.021 |
| interval - supervised_soft | balanced accuracy | MHIST official, 10 draws | +1.77 | 7/10 | 0.344 |
| supported_counts - hsrl_soft | balanced accuracy | Gleason, 15 runs | +2.02 | 12/15 | 0.035 |
| supported_rs - hsrl_rs | balanced accuracy | MHIST paper-like, 5 draws | +1.44 | 4/5 | 0.375 |
| interval_rs - hsrl_rs | balanced accuracy | MHIST paper-like, 5 draws | +1.77 | 5/5 | 0.062 |
| supported_rs - hsrl_rs | accuracy | MHIST paper-like, 5 draws | +0.59 | 4/5 | 0.375 |
| supported_linked - hsrl_soft | pseudo-label precision at 70% coverage | Gleason, 15 runs | +2.47 | 13/15 | 0.007 |
| interval_linked - hsrl_soft | pseudo-label precision at 70% coverage | Gleason, 15 runs | +2.66 | 12/15 | 0.035 |
| supported - hsrl_soft | coverage at 90% pseudo-label precision | MHIST official, 10 draws | +3.39 | 8/10 | 0.109 |
| interval - hsrl_soft | coverage at 90% pseudo-label precision | MHIST official, 10 draws | +3.13 | 8/10 | 0.109 |

MHIST coverage at 90% pseudo-label precision (means, %): HSRL soft 74.1, supported 77.5, interval 77.3.

## A3. Agreement with a pathologist panel (MHIST official split, 10 draws)

Each model's prediction against the majority of six of the seven pathologists, averaged over which one is left out; a 3–3 tie counts as half. The same rule applied to the left-out pathologist's own vote gives the single-pathologist reference: **78.1%** (REPORT §12.17: 78.1%).

| method | agreement with the other six (%) | accuracy vs the 7-reader majority (%) |
|---|---|---|
| hsrl | 76.7 | 77.5 |
| hsrl_soft | 76.6 | 77.2 |
| supported | 77.8 | 78.5 |
| interval | 78.2 | 78.8 |
| supervised_soft | 77.7 | 78.3 |

interval − hsrl: +1.47 points, higher in 7/10, p = 0.344

supported − hsrl: +1.11 points, higher in 8/10, p = 0.109

interval − hsrl_soft: +1.61 points, higher in 7/10, p = 0.344

supported − hsrl_soft: +1.25 points, higher in 8/10, p = 0.109

## A4. Stage I collapse, Gleason fold 0 seed 0

Feature spread on the validation images divided by the spread before training (A3.3: collapse < 0.1, escape > 0.5). Values in collapse_f0s0.csv.

| epoch | HSRL | Supported ordering | Interval loss |
|---|---|---|---|
| -1 | 1.000 | 1.000 | 1.000 |
| 0 | 0.568 | 0.564 | 2.266 |
| 5 | 0.104 | 0.112 | 2.401 |
| 10 | 0.060 | 0.073 | 2.229 |
| 15 | 0.044 | 0.077 | 2.299 |
| 20 | 0.037 | 1.605 | 2.315 |
| 25 | 0.048 | 1.891 | 2.321 |
| 29 | 0.394 | 2.220 | 2.290 |
