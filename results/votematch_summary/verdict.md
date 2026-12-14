# D59 VoteMatch on MHIST (additional experiment, separate from the plan): pre-registered readings

Recorded before running in ASSUMPTIONS.md (D59). Official split, 10 draws, paired with D57's FixMatch+. Final (EMA) models; test votes used only to score. Runs not yet finished show as 'incomplete'.

## Methods (mean over draws)

| method | n | bal acc | SD | worst | acc | soft Brier | soft Brier, val temp. | flag AUROC | acc 4–3 | conf 4–3 | pred SSA % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| VoteMatch (soft targets + unsure-image term) | 10 | 76.941 | 3.803 | 72.151 | 80.594 | 0.063 | 0.066 | 0.664 | 61.707 | 65.663 | 29.028 |
| VoteMatch, soft targets only | 10 | 81.489 | 3.250 | 75.913 | 83.460 | 0.064 | 0.058 | 0.686 | 61.524 | 74.867 | 34.227 |
| FixMatch+ (D57) | 10 | 79.698 | 3.354 | 74.177 | 81.730 | 0.109 | 0.064 | 0.621 | 60.976 | 91.781 | 34.463 |
| FixMatch (D53) | 10 | 78.264 | 3.478 | 72.557 | 80.993 | 0.119 | 0.069 | 0.617 | 60.976 | 92.969 | 32.190 |
| HSRL, soft Stage II | 10 | 76.798 | 2.578 | 73.099 | 77.206 | 0.088 | 0.082 | 0.604 | 56.402 | 78.482 | 41.402 |
| Supervised, soft targets | 10 | 76.194 | 2.004 | 73.656 | 78.291 | 0.068 | 0.077 | 0.654 | 56.463 | 66.422 | 35.138 |

soft Brier: squared distance between the predicted SSA probability and the pathologists' vote share (lower = follows the votes). flag AUROC: how well the model's uncertainty picks out images the pathologists did not agree on unanimously. val temp.: after a temperature fitted on the run's validation labels. acc / conf 4–3: accuracy and mean confidence on images split 4–3.

## Pre-registered readings

| reading | comparison | metric | mean | better | ci95 | rule | verdict |
|---|---|---|---|---|---|---|---|
| H1 primary: non-inferior accuracy | vm_full − fixmatch_plus | bal | -2.760 | 3/10 | [-5.595, +0.082] | mean ≥ −0.5 | no |
| H2 primary: follows the votes | vm_full − fixmatch_plus | soft_brier | -0.046 | 10/10 | [-0.056, -0.036] | mean ≤ −0.010, lower in ≥ 8/10 | PASS |
| H2T primary: follows the votes, both temperature-scaled | vm_full − fixmatch_plus | soft_brier_T | 0.001 | 5/10 | [-0.005, +0.007] | mean ≤ −0.010, lower in ≥ 8/10 | no |
| H3 primary: accuracy gain | vm_full − fixmatch_plus | bal | -2.760 | 3/10 | [-5.595, +0.082] | mean ≥ +1.0, higher in ≥ 8/10 | no |
| H1 secondary: non-inferior accuracy | vm_soft − fixmatch_plus | bal | 1.790 | 7/10 | [-0.798, +4.382] | mean ≥ −0.5 | PASS |
| H2 secondary: follows the votes | vm_soft − fixmatch_plus | soft_brier | -0.045 | 10/10 | [-0.057, -0.033] | mean ≤ −0.010, lower in ≥ 8/10 | PASS |
| H2T secondary: follows the votes, both temperature-scaled | vm_soft − fixmatch_plus | soft_brier_T | -0.006 | 8/10 | [-0.014, +0.001] | mean ≤ −0.010, lower in ≥ 8/10 | no |
| H3 secondary: accuracy gain | vm_soft − fixmatch_plus | bal | 1.790 | 7/10 | [-0.798, +4.382] | mean ≥ +1.0, higher in ≥ 8/10 | no |
| unsure-image term, accuracy | vm_full − vm_soft | bal | -4.550 | 2/10 | [-7.682, -1.415] | reported | — |
| unsure-image term, soft Brier | vm_full − vm_soft | soft_brier | -0.001 | 6/10 | [-0.008, +0.006] | reported | — |
| vs HSRL soft, accuracy | vm_full − hsrl_soft | bal | 0.140 | 5/10 | [-2.475, +2.760] | mean ≥ +1.0, higher in ≥ 8/10 | no |

**Primary finding (vm_full: as accurate as FixMatch+ and follows the votes): does not hold; but not beyond a validation temperature on FixMatch+ (H2T fails).**
