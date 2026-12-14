# D51: vote-preserving Stage III ("pseudo-votes") on MHIST (pre-registered readings)

BA = balanced accuracy against the majority label (points). SB = mean squared difference between the predicted SSA probability and the SSA vote share on the test set (lower = the model follows the votes more closely). Paired by draw, 10 draws, one shared test set. CI = t-interval over draws. Rules: BA gain = mean ≥ +1.0 and higher in ≥ 8/10; BA loss = mean ≤ −1.0 and higher in ≤ 2/10; SB better = mean ≤ −0.010 and lower in ≥ 8/10; SB worse = mean ≥ +0.010 and lower in ≤ 2/10. Recorded before running in ASSUMPTIONS.md (D51).

## Means over draws (test)

| config | what | n | bal_acc | acc | soft Brier | Brier | split-flag AUROC | acc, confident half | acc 7–0 | acc 6–1 | acc 5–2 | acc 4–3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| supervised_soft | supervised, soft labels (no unlabelled data) | 10 | 76.194 | 78.291 | 0.068 | 0.152 | 0.654 | 90.656 | 87.647 | 83.684 | 72.473 | 56.463 |
| hsrl_soft | HSRL, soft Stage II (hard Stage III) | 10 | 76.798 | 77.206 | 0.088 | 0.163 | 0.604 | 88.176 | 87.771 | 81.842 | 69.624 | 56.402 |
| interval | interval Stage I (hard Stage III) | 10 | 77.960 | 78.782 | 0.088 | 0.155 | 0.616 | 90.143 | 89.288 | 83.750 | 72.419 | 56.098 |
| pv_none | HSRL, Stage III on labelled images only (soft targets) | 10 | 75.680 | 75.742 | 0.075 | 0.168 | 0.626 | 87.746 | 87.647 | 80.395 | 65.968 | 54.756 |
| pv_softlab | HSRL, soft labelled targets, hard pseudo-labels at 0.85 | 10 | 76.517 | 76.960 | 0.078 | 0.159 | 0.622 | 89.180 | 87.461 | 81.908 | 69.462 | 55.610 |
| pv_softpseudo | HSRL, soft labelled targets, soft pseudo-labels at 0.85 | 10 | 75.531 | 76.899 | 0.073 | 0.159 | 0.620 | 89.611 | 86.873 | 81.875 | 69.624 | 56.280 |
| pv_all | HSRL, pseudo-votes on the whole pool | 10 | 74.337 | 77.144 | 0.071 | 0.159 | 0.621 | 90.492 | 85.728 | 82.303 | 70.484 | 58.232 |
| pv_all_sharp | HSRL, pseudo-votes on the whole pool, sharpened (T = 0.5) | 10 | 75.204 | 77.932 | 0.074 | 0.149 | 0.625 | 91.516 | 86.440 | 83.158 | 71.667 | 58.598 |
| hard_all | HSRL, hard pseudo-labels on the whole pool | 10 | 75.125 | 77.912 | 0.095 | 0.159 | 0.618 | 91.557 | 86.749 | 83.388 | 70.914 | 58.293 |
| supsoft_none | supervised soft, then Stage III on labelled images only | 10 | 76.536 | 78.424 | 0.068 | 0.152 | 0.657 | 90.717 | 87.926 | 83.651 | 72.312 | 56.951 |
| supsoft_pv_all | supervised soft, then pseudo-votes on the whole pool | 10 | 76.655 | 78.843 | 0.066 | 0.152 | 0.654 | 91.742 | 87.833 | 84.474 | 72.849 | 57.500 |
| interval_pv_all | interval Stage I, pseudo-votes on the whole pool | 10 | 77.300 | 78.731 | 0.067 | 0.150 | 0.632 | 91.496 | 88.173 | 84.178 | 72.634 | 56.951 |

## R1 main: pseudo-votes vs HSRL's Stage III

| comparison | BA mean | BA draws | BA ci95 | BA verdict | SB mean | SB draws | SB ci95 | SB verdict |
|---|---|---|---|---|---|---|---|---|
| pv_all − hsrl_soft | -2.460 | 2/10 higher | [-4.04, -0.88] | LOSS | -0.017 | 10/10 lower | [-0.0231, -0.0106] | BETTER |

**Reading:** vote-preserving Stage III does not pass (needs SB BETTER and no BA LOSS); no accuracy gain by the rule. [pv_all − hsrl_soft: BA LOSS, SB BETTER]

## R2 does the unlabelled pool add anything? (same Stage III with and without it)

| comparison | BA mean | BA draws | BA ci95 | BA verdict | SB mean | SB draws | SB ci95 | SB verdict |
|---|---|---|---|---|---|---|---|---|
| pv_all − pv_none | -1.340 | 2/10 higher | [-2.64, -0.04] | LOSS | -0.004 | 10/10 lower | [-0.0051, -0.0024] | no change |
| supsoft_pv_all − supsoft_none | 0.120 | 4/10 higher | [-0.83, +1.07] | no change | -0.002 | 9/10 lower | [-0.0036, -0.0011] | no change |
| pv_none − hsrl_soft | -1.120 | 3/10 higher | [-2.13, -0.11] | no change | -0.013 | 10/10 lower | [-0.0189, -0.0072] | BETTER |

**Reading:** pv_all − pv_none: BA LOSS, SB no change; supsoft_pv_all − supsoft_none: BA no change, SB no change; pv_none − hsrl_soft: BA no change, SB BETTER. The pool is credited only where the first two show a BA GAIN or an SB BETTER.

## R3 against the plain soft-label baseline (supervised, no unlabelled data)

| comparison | BA mean | BA draws | BA ci95 | BA verdict | SB mean | SB draws | SB ci95 | SB verdict |
|---|---|---|---|---|---|---|---|---|
| pv_all − supervised_soft | -1.860 | 1/10 higher | [-3.77, +0.05] | LOSS | 0.003 | 4/10 lower | [-0.0002, +0.0060] | no change |
| supsoft_pv_all − supervised_soft | 0.460 | 7/10 higher | [-0.38, +1.30] | no change | -0.003 | 10/10 lower | [-0.0034, -0.0018] | no change |
| interval_pv_all − supervised_soft | 1.110 | 7/10 higher | [-0.35, +2.56] | no change | -0.001 | 5/10 lower | [-0.0039, +0.0013] | no change |
| supsoft_none − supervised_soft | 0.340 | 7/10 higher | [-0.39, +1.08] | no change | -0.000 | 7/10 lower | [-0.0010, +0.0004] | no change |
| hsrl_soft − supervised_soft | 0.600 | 6/10 higher | [-1.08, +2.29] | no change | 0.020 | 0/10 lower | [+0.0126, +0.0269] | WORSE |

**Reading:** pv_all − supervised_soft: BA LOSS, SB no change; supsoft_pv_all − supervised_soft: BA no change, SB no change; interval_pv_all − supervised_soft: BA no change, SB no change. A method beats the plain baseline only with a BA GAIN, or an SB BETTER without a BA LOSS.

## R4 components (one change at a time)

| comparison | BA mean | BA draws | BA ci95 | BA verdict | SB mean | SB draws | SB ci95 | SB verdict |
|---|---|---|---|---|---|---|---|---|
| pv_softlab − hsrl_soft | -0.280 | 4/10 higher | [-0.90, +0.34] | no change | -0.010 | 10/10 lower | [-0.0130, -0.0074] | BETTER |
| pv_softpseudo − pv_softlab | -0.990 | 0/10 higher | [-1.55, -0.42] | no change | -0.005 | 8/10 lower | [-0.0085, -0.0014] | no change |
| pv_all − pv_softpseudo | -1.190 | 2/10 higher | [-2.98, +0.60] | LOSS | -0.002 | 7/10 lower | [-0.0038, +0.0004] | no change |
| pv_all_sharp − pv_all | 0.870 | 8/10 higher | [+0.31, +1.42] | no change | 0.002 | 2/10 lower | [-0.0000, +0.0046] | no change |
| hard_all − hsrl_soft | -1.670 | 2/10 higher | [-3.01, -0.34] | LOSS | 0.006 | 2/10 lower | [-0.0008, +0.0139] | no change |
| pv_all − hard_all | -0.790 | 4/10 higher | [-1.80, +0.23] | no change | -0.023 | 10/10 lower | [-0.0299, -0.0169] | BETTER |

**Reading:** pv_softlab − hsrl_soft: BA no change, SB BETTER; pv_softpseudo − pv_softlab: BA no change, SB no change; pv_all − pv_softpseudo: BA LOSS, SB no change; pv_all_sharp − pv_all: BA no change, SB no change; hard_all − hsrl_soft: BA LOSS, SB no change; pv_all − hard_all: BA no change, SB BETTER.

## R5 with the interval Stage I

| comparison | BA mean | BA draws | BA ci95 | BA verdict | SB mean | SB draws | SB ci95 | SB verdict |
|---|---|---|---|---|---|---|---|---|
| interval_pv_all − pv_all | 2.960 | 9/10 higher | [+1.41, +4.51] | GAIN | -0.004 | 9/10 lower | [-0.0066, -0.0018] | no change |
| interval_pv_all − interval | -0.660 | 5/10 higher | [-1.79, +0.47] | no change | -0.021 | 10/10 lower | [-0.0236, -0.0176] | BETTER |

**Reading:** interval_pv_all − pv_all: BA GAIN, SB no change; interval_pv_all − interval: BA no change, SB BETTER.

## Checks

| check | identical / runs |
|---|---|
| preds_stage2_test: pv_none = hsrl_soft | 10/10 |
| preds_stage2_test: pv_softlab = hsrl_soft | 10/10 |
| preds_stage2_test: pv_softpseudo = hsrl_soft | 10/10 |
| preds_stage2_test: pv_all = hsrl_soft | 10/10 |
| preds_stage2_test: pv_all_sharp = hsrl_soft | 10/10 |
| preds_stage2_test: hard_all = hsrl_soft | 10/10 |
| preds_stage2_test: interval_pv_all = interval | 10/10 |
| preds_supervised_test: supsoft_none = supervised_soft | 10/10 |
| preds_supervised_test: supsoft_pv_all = supervised_soft | 10/10 |
