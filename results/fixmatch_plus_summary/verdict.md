# D57 FixMatch+ on MHIST (additional experiment, separate from the plan): pre-registered readings

Recorded before running in ASSUMPTIONS.md (D57). Final (or EMA) models; votes of test images are used for scoring only. Runs not yet finished show as 'incomplete'.

## Selection (validation balanced accuracy, official split, draws 0–4; test not read)

| config | what | mean val BA |
|---|---|---|
| fm_default | FixMatch as run in D53 (constant lr, last-step model) | 79.030 |
| fm_ema | + EMA of the weights for evaluation | 78.300 |
| fm_ema_cos | + cosine learning-rate decay | 78.690 |
| fm_ema_cos_da | + distribution alignment (labelled vote prior) | 78.990 |
| fm_ema_cos_da_long | + twice the steps (3,600) | 79.680 |

Rule: simplest candidate within 0.25 points of the best mean validation balanced accuracy, official split, draws 0-4 (test never read). **Chosen: `fm_ema_cos_da_long`.**

## Official split, 10 draws

| config | n | bal acc | SD of BA | worst draw | acc | soft Brier | predicted SSA % |
|---|---|---|---|---|---|---|---|
| fm_ema_cos_da_long | 10 | 79.698 | 3.354 | 74.177 | 81.730 | 0.109 | 34.463 |
| fm_default | 10 | 78.264 | 3.478 | 72.557 | 80.993 | 0.119 | 32.190 |
| hsrl_soft | 10 | 76.798 | 2.578 | 73.099 | 77.206 | 0.088 | 41.402 |
| supervised_soft | 10 | 76.194 | 2.004 | 73.656 | 78.291 | 0.068 | 35.138 |

R1 (primary: held-out draws 5–9, PASS = mean ≥ +1.0 and ≥ 4/5) and the 10-draw view (≥ 8/10; draws 0–4 helped choose the config, so it is biased upwards). R2 against HSRL is reported.

| comparison | metric | draws | mean | higher | ci95 | verdict |
|---|---|---|---|---|---|---|
| fm_ema_cos_da_long − fm_default | BA | 5–9 | 1.650 | 3/5 | [-1.70, +5.00] | no |
| fm_ema_cos_da_long − fm_default | BA | 0–9 | 1.430 | 7/10 | [-0.09, +2.96] | no |
| fm_ema_cos_da_long − hsrl_soft | BA | 0–9 | 2.900 | 8/10 | [+0.88, +4.92] | PASS |
| fm_ema_cos_da_long − fm_default | accuracy | 5–9 | 1.000 | 3/5 | [-0.65, +2.65] | no |

## Paper-like protocol (random split, 10% of all images labelled), draws 0–4

| config | n | bal acc | SD of BA | worst draw | acc | soft Brier | predicted SSA % |
|---|---|---|---|---|---|---|---|
| fm_ema_cos_da_long | 5 | 83.945 | 0.893 | 82.540 | 86.428 | 0.087 | 30.706 |
| fm_default | 5 | 81.949 | 1.648 | 79.684 | 85.384 | 0.094 | 28.884 |
| hsrl | 5 | 80.117 | 1.068 | 79.060 | 83.767 | 0.083 | 28.987 |
| hsrl_soft | 5 | 81.186 | 1.158 | 79.982 | 83.685 | 0.065 | 31.689 |

`fm_default` here is D55's `fixmatch_rs`; `hsrl` is D48's `hsrl_rs`. The paper reports 86.18% accuracy on a test set we do not have, so the comparison with it is descriptive.

| comparison | metric | draws | mean | higher | ci95 | verdict |
|---|---|---|---|---|---|---|
| fm_ema_cos_da_long − fm_default | accuracy | 0–4 | 1.040 | 5/5 | [-0.07, +2.16] | PASS |
| fm_ema_cos_da_long − fm_default | BA | 0–4 | 2.000 | 5/5 | [+0.79, +3.21] | PASS |
| fm_ema_cos_da_long − hsrl | accuracy | 0–4 | 2.660 | 5/5 | [+1.03, +4.29] | PASS |
