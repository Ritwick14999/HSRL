# D61 VoteMatch (soft votes) on the paper-like MHIST protocol (additional experiment, separate from the plan)

Pre-registered in ASSUMPTIONS.md (D61) before any run. Random split, 10% of all images labelled, draws 0–4, paired with D57's paper-like FixMatch+ (same config, draws and seeds; only the labelled targets differ). Final (EMA) models; test votes used only to score. p = exact two-sided sign test; with 5 draws the smallest possible p is 0.0625. Runs not yet finished show as 'incomplete'.

## Methods (mean over draws)

| method | n | acc | acc_min | acc_max | bal | soft_brier | acc_43 | conf_43 | flag43_auroc | ssa_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| VoteMatch, soft votes (D61) | 5 | 85.916 | 84.647 | 87.922 | 82.884 | 0.054 | 62.067 | 74.780 | 0.749 | 29.621 |
| FixMatch+ (D57) | 5 | 86.428 | 85.568 | 87.513 | 83.945 | 0.087 | 62.614 | 93.293 | 0.689 | 30.706 |
| FixMatch (D55) | 5 | 85.384 | 84.237 | 87.001 | 81.949 | 0.094 | 59.762 | 94.326 | 0.676 | 28.884 |
| HSRL, paper settings (D48) | 5 | 83.767 | 80.962 | 86.387 | 80.117 | 0.083 | 60.029 | 88.072 | 0.663 | 28.987 |

## Readings

| reading | comparison | metric | mean | ci95 | higher | p | rule | verdict |
|---|---|---|---|---|---|---|---|---|
| V1 (primary) accuracy | vm_soft_rs − fixmatch_plus_rs | acc | -0.510 | [-1.52, +0.49] | 1/5 | 0.625 | mean ≥ +1.0, higher in ≥ 4/5 | no |
| V2 balanced accuracy | vm_soft_rs − fixmatch_plus_rs | bal | -1.060 | [-3.48, +1.36] | 2/5 | 1.000 | mean ≥ +1.0, higher in ≥ 4/5 | no |
| soft Brier | vm_soft_rs − fixmatch_plus_rs | soft_brier | -0.034 | [-0.04, -0.03] | 0/5 | 0.062 | reported | — |
| confidence on 4–3 images | vm_soft_rs − fixmatch_plus_rs | conf_43 | -18.510 | [-19.20, -17.82] | 0/5 | 0.062 | reported | — |
| flags 4–3 images | vm_soft_rs − fixmatch_plus_rs | flag43_auroc | 0.060 | [+0.04, +0.08] | 5/5 | 0.062 | reported | — |
| vs HSRL, paper settings | vm_soft_rs − hsrl_rs | acc | 2.150 | [+0.44, +3.86] | 5/5 | 0.062 | reported | — |

**V3, the paper's 86.18% (descriptive; the paper's test set is not ours): VoteMatch is level with it: mean accuracy 85.92% (draws 84.65–87.92; 2/5 above 86.18).**
