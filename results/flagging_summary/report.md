# ADDITIONAL ANALYSIS (not part of the professor's plan): flagging disputed images and agreement with a pathologist panel (D60 part B)

> Separate from the professor's plan (SEPARATION RULE). No training. Chosen after the D59 results were known: exploratory, not pre-registered. MHIST official split, draws 0–9, final models; test votes used only to score. p = two-sided exact sign test over the 10 paired draws.

Temperature check: largest change of the 4–3 flag AUROC under T = 2, 4, 8 (FixMatch+, 10 draws): 1.88e-05.

## Means over 10 draws

| method | acc | bal acc | flags 4–3 images (AUROC) | flags any disputed image (AUROC) | acc, most confident 80% | agrees with the other six pathologists | mean confidence on 4–3 |
|---|---|---|---|---|---|---|---|
| VoteMatch, soft targets | 83.5 | 81.5 | 0.704 | 0.686 | 88.5 | 82.4 | 74.9 |
| VoteMatch, + unsure-image term | 80.6 | 76.9 | 0.684 | 0.664 | 86.4 | 79.5 | 65.7 |
| FixMatch+ | 81.7 | 79.7 | 0.646 | 0.621 | 87.5 | 80.7 | 91.8 |
| FixMatch | 81.0 | 78.3 | 0.639 | 0.617 | 86.3 | 79.9 | 93.0 |
| HSRL, soft Stage II | 77.2 | 76.8 | 0.602 | 0.604 | 82.7 | 76.6 | 78.5 |
| supervised, soft targets | 78.3 | 76.2 | 0.673 | 0.654 | 83.6 | 77.7 | 66.4 |
| a single pathologist (vs the other six) | | | | | | 78.1 | |

## Paired against FixMatch+ (10 draws)

| method | metric | Δ | 95% CI | higher | p |
|---|---|---|---|---|---|
| VoteMatch, soft targets | flag43_auroc | +0.058 | [+0.038, +0.078] | 10/10 | 0.002 |
| VoteMatch, soft targets | flag_disputed_auroc | +0.065 | [+0.040, +0.089] | 9/10 | 0.021 |
| VoteMatch, soft targets | acc_top80 | +0.999 | [-0.906, +2.904] | 8/10 | 0.109 |
| VoteMatch, soft targets | panel | +1.677 | [+0.031, +3.324] | 8/10 | 0.109 |
| VoteMatch, soft targets | acc | +1.730 | [+0.090, +3.370] | 8/10 | 0.109 |
| VoteMatch, soft targets | bal_acc | +1.792 | [-0.798, +4.382] | 7/10 | 0.344 |
| VoteMatch, + unsure-image term | flag43_auroc | +0.038 | [+0.017, +0.060] | 9/10 | 0.021 |
| VoteMatch, + unsure-image term | flag_disputed_auroc | +0.043 | [+0.023, +0.063] | 10/10 | 0.002 |
| VoteMatch, + unsure-image term | acc_top80 | -1.152 | [-3.205, +0.901] | 4/10 | 0.754 |
| VoteMatch, + unsure-image term | panel | -1.206 | [-3.193, +0.780] | 4/10 | 0.754 |
| VoteMatch, + unsure-image term | acc | -1.136 | [-3.321, +1.048] | 5/10 | 1.000 |
| VoteMatch, + unsure-image term | bal_acc | -2.757 | [-5.595, +0.082] | 3/10 | 0.344 |
| FixMatch | flag43_auroc | -0.007 | [-0.022, +0.008] | 4/10 | 0.754 |
| FixMatch | flag_disputed_auroc | -0.004 | [-0.018, +0.010] | 3/10 | 0.344 |
| FixMatch | acc_top80 | -1.165 | [-2.777, +0.447] | 4/10 | 0.754 |
| FixMatch | panel | -0.737 | [-1.743, +0.269] | 4/10 | 0.754 |
| FixMatch | acc | -0.737 | [-1.846, +0.372] | 3/10 | 0.508 |
| FixMatch | bal_acc | -1.434 | [-2.961, +0.094] | 3/10 | 0.344 |
| HSRL, soft Stage II | flag43_auroc | -0.044 | [-0.070, -0.018] | 1/10 | 0.021 |
| HSRL, soft Stage II | flag_disputed_auroc | -0.017 | [-0.037, +0.002] | 2/10 | 0.109 |
| HSRL, soft Stage II | acc_top80 | -4.827 | [-6.321, -3.333] | 0/10 | 0.002 |
| HSRL, soft Stage II | panel | -4.085 | [-5.357, -2.814] | 0/10 | 0.002 |
| HSRL, soft Stage II | acc | -4.524 | [-5.880, -3.168] | 0/10 | 0.002 |
| HSRL, soft Stage II | bal_acc | -2.899 | [-4.919, -0.879] | 2/10 | 0.109 |
| supervised, soft targets | flag43_auroc | +0.028 | [+0.007, +0.049] | 7/10 | 0.344 |
| supervised, soft targets | flag_disputed_auroc | +0.033 | [+0.018, +0.049] | 9/10 | 0.021 |
| supervised, soft targets | acc_top80 | -3.905 | [-5.584, -2.226] | 0/10 | 0.002 |
| supervised, soft targets | panel | -3.006 | [-4.449, -1.564] | 0/10 | 0.002 |
| supervised, soft targets | acc | -3.439 | [-4.898, -1.980] | 0/10 | 0.002 |
| supervised, soft targets | bal_acc | -3.504 | [-5.789, -1.219] | 1/10 | 0.021 |

## Example images (draw 0 models; typical, by the rule in the script header)

| group | images in group | both models give the majority answer | image | SSA votes of 7 | FixMatch+ P(SSA) | VoteMatch P(SSA) | FixMatch+ confidence | VoteMatch confidence | group mean confidence FixMatch+ / VoteMatch | 10-draw mean P(SSA) FixMatch+ / VoteMatch |
|---|---|---|---|---|---|---|---|---|---|---|
| 7-0 HP | 186 | 183 | MHIST_alr | 0 | 0.009 | 0.050 | 0.991 | 0.950 | 0.981 / 0.944 | 0.011 / 0.085 |
| 7-0 SSA | 137 | 97 | MHIST_cbg | 7 | 0.961 | 0.891 | 0.961 | 0.891 | 0.976 / 0.888 | 0.729 / 0.810 |
| 4-3 split | 164 | 77 | MHIST_cus | 4 | 0.991 | 0.795 | 0.991 | 0.795 | 0.960 / 0.783 | 0.755 / 0.523 |
