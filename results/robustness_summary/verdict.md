# D62 robustness to synthetic shifts (additional analysis, not part of the professor's plan)

Pre-registered in ASSUMPTIONS.md (D62) before any model was run. MHIST official split, 10 draws, final saved models; no training. The shifts are synthetic changes of the test images (stain, colour, blur), NOT images from a new hospital or scanner. Test labels and votes are used only to score.

## Mean over draws

clean / shift = clean test set / mean over the 9 shifted conditions; drop = clean BA − shifted BA; NLL = cross-entropy against the majority label; soft Brier against the clean vote share; conf = mean confidence.

| method | clean_bal | shift_bal | drop_bal | clean_nll | shift_nll | shift_acc | shift_soft_brier | shift_conf |
|---|---|---|---|---|---|---|---|---|
| VoteMatch, soft votes | 81.495 | 76.716 | 4.779 | 0.420 | 0.503 | 80.434 | 0.087 | 85.983 |
| VoteMatch, + unsure-image term | 76.899 | 72.528 | 4.372 | 0.451 | 0.483 | 77.813 | 0.077 | 75.306 |
| FixMatch+ | 79.662 | 74.931 | 4.731 | 0.742 | 0.861 | 78.930 | 0.131 | 94.585 |
| FixMatch | 78.280 | 73.347 | 4.933 | 0.864 | 0.988 | 77.975 | 0.141 | 95.181 |
| Supervised, soft targets | 76.298 | 70.254 | 6.044 | 0.469 | 0.512 | 75.035 | 0.086 | 74.164 |
| Supervised, hard targets | 75.015 | 69.405 | 5.610 | 0.719 | 0.802 | 74.315 | 0.147 | 91.479 |
| HSRL, soft Stage II | 76.818 | 70.410 | 6.408 | 0.542 | 0.569 | 74.164 | 0.104 | 81.218 |
| HSRL | 74.690 | 68.223 | 6.467 | 0.586 | 0.682 | 73.900 | 0.138 | 89.179 |

## Balanced accuracy by condition (mean over draws)

| method | clean | stain_1 | stain_2 | stain_3 | colour_1 | colour_2 | colour_3 | blur_1 | blur_2 | blur_3 |
|---|---|---|---|---|---|---|---|---|---|---|
| VoteMatch, soft votes | 81.5 | 81.5 | 81.2 | 80.4 | 81.1 | 80.4 | 79.0 | 82.3 | 67.4 | 57.1 |
| VoteMatch, + unsure-image term | 76.9 | 76.9 | 76.6 | 75.9 | 76.9 | 75.9 | 74.7 | 77.0 | 62.5 | 56.3 |
| FixMatch+ | 79.7 | 79.7 | 79.8 | 78.9 | 79.9 | 79.1 | 77.4 | 80.6 | 64.3 | 54.8 |
| FixMatch | 78.3 | 78.2 | 78.1 | 77.4 | 77.8 | 76.5 | 75.6 | 78.8 | 62.4 | 55.3 |
| Supervised, soft targets | 76.3 | 76.1 | 76.0 | 74.6 | 75.5 | 73.9 | 69.5 | 76.0 | 58.4 | 52.2 |
| Supervised, hard targets | 75.0 | 75.1 | 74.7 | 73.3 | 74.7 | 72.6 | 68.0 | 75.4 | 59.2 | 51.6 |
| HSRL, soft Stage II | 76.8 | 76.7 | 76.7 | 75.3 | 75.9 | 73.7 | 68.9 | 76.6 | 58.9 | 51.1 |
| HSRL | 74.7 | 74.7 | 74.2 | 72.6 | 73.2 | 70.9 | 66.5 | 74.7 | 56.7 | 50.5 |

## Pre-registered readings (p = exact two-sided sign test)

| pair | role | reading | rule | mean | ci95 | higher/lower | p | verdict |
|---|---|---|---|---|---|---|---|---|
| vm_soft − fixmatch_plus | primary | R1 robustness (drop in BA) | drop ≤ −1.0, smaller in ≥ 8/10 | 0.048 | [-1.297, +1.393] | 5/5 | 1.000 | no |
| vm_soft − fixmatch_plus | primary | R2 shifted BA | ≥ +1.0, higher in ≥ 8/10 | 1.785 | [-0.428, +3.998] | 6/4 | 0.754 | no |
| vm_soft − fixmatch_plus | primary | R3 shifted NLL | lower in ≥ 8/10 | -0.358 | [-0.483, -0.232] | 0/10 | 0.002 | PASS |
| supervised_soft − supervised | secondary | R1 robustness (drop in BA) | drop ≤ −1.0, smaller in ≥ 8/10 | 0.434 | [-0.279, +1.146] | 6/4 | 0.754 | no |
| supervised_soft − supervised | secondary | R2 shifted BA | ≥ +1.0, higher in ≥ 8/10 | 0.849 | [-0.345, +2.043] | 6/4 | 0.754 | no |
| supervised_soft − supervised | secondary | R3 shifted NLL | lower in ≥ 8/10 | -0.290 | [-0.358, -0.222] | 0/10 | 0.002 | PASS |
| hsrl_soft − hsrl | secondary | R1 robustness (drop in BA) | drop ≤ −1.0, smaller in ≥ 8/10 | -0.058 | [-0.552, +0.436] | 6/4 | 0.754 | no |
| hsrl_soft − hsrl | secondary | R2 shifted BA | ≥ +1.0, higher in ≥ 8/10 | 2.186 | [+1.269, +3.103] | 10/0 | 0.002 | PASS |
| hsrl_soft − hsrl | secondary | R3 shifted NLL | lower in ≥ 8/10 | -0.114 | [-0.159, -0.069] | 1/9 | 0.021 | PASS |

**Peterson's robustness claim, on these synthetic shifts: supported (primary passes R3 shifted NLL; same direction in hsrl_soft − hsrl, supervised_soft − supervised).**

## Context (descriptive, not a pre-registered reading)

NLL gap on the clean test set vs on the shifted sets (mean over draws, a − b). If the two are close, the lower shifted NLL comes from better calibration overall rather than extra robustness to the shifts.

- vm_soft − fixmatch_plus: clean NLL -0.322, shifted NLL -0.358
- supervised_soft − supervised: clean NLL -0.250, shifted NLL -0.290
- hsrl_soft − hsrl: clean NLL -0.043, shifted NLL -0.114
