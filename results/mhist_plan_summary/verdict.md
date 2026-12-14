# D49: next steps of the extension plan on MHIST (pre-registered readings)

Balanced accuracy in points, paired by draw (10 draws, one shared test set). Pass = mean ≥ +1.0 and positive in ≥ 8/10 draws (relaxation check: ≥ 4/5). CI = t-interval over draws. Recorded before running in ASSUMPTIONS.md (D49).

## Means over draws (test, %)

| config | what | n | acc | bal_acc | macro_f1 | brier |
|---|---|---|---|---|---|---|
| hsrl |  | 10 | 77.53 | 74.73 | 75.04 | 16.93 |
| hsrl_no_t2 |  | 10 | 78.07 | 75.54 | 75.86 | 16.60 |
| hsrl_soft |  | 10 | 77.21 | 76.80 | 75.99 | 16.25 |
| supervised_soft |  | 10 | 78.29 | 76.19 | 76.38 | 15.25 |
| supported |  | 10 | 78.46 | 77.82 | 77.25 | 15.59 |
| interval |  | 10 | 78.78 | 77.96 | 77.47 | 15.47 |
| worstcase |  | 10 | 78.41 | 77.67 | 77.12 | 15.55 |
| joint |  | 10 | 78.31 | 77.65 | 77.07 | 15.79 |
| agree_weighted | agreement weighting | 10 | 78.22 | 77.46 | 76.94 | 15.58 |
| inml | InML (Huai et al. 2018) | 10 | 77.98 | 77.17 | 76.65 | 15.50 |
| hsrl_soft_no_t2 | HSRL without term 2 | 10 | 77.12 | 76.47 | 75.84 | 15.94 |
| supported_t2reg | supported, term 2 unfiltered | 10 | 78.08 | 77.30 | 76.78 | 15.60 |
| drop_contradicted | drop contradicted only | 10 | 77.94 | 77.41 | 76.73 | 15.83 |
| drop_random | drop the same number at random | 10 | 77.65 | 76.45 | 76.16 | 15.75 |
| joint_relax | joint, LP relaxation | 5 | 77.99 | 77.76 | 76.89 | 16.11 |
| hsrl_soft_tau70 |  | 10 | 78.64 | 75.61 | 76.20 | 15.73 |
| supported_tau70 |  | 10 | 79.29 | 77.14 | 77.37 | 15.49 |
| hsrl_soft_tau95 |  | 10 | 75.74 | 76.70 | 75.01 | 16.92 |
| supported_tau95 |  | 10 | 75.84 | 76.72 | 75.10 | 16.81 |
| sampled | supported-order sampling + HSRL loss (D50) | 10 | 77.15 | 76.47 | 75.82 | 16.14 |
| sampled_interval | supported-order sampling + interval loss (D50) | 10 | 79.06 | 78.28 | 77.77 | 15.17 |

## R1 agreement weighting (plan §7)

| comparison | mean | up | ci95 | pass |
|---|---|---|---|---|
| agree_weighted − hsrl_soft | 0.66 | 6/10 | [-0.66, +1.99] | no |
| supported − agree_weighted | 0.36 | 7/10 | [-1.05, +1.77] | no |
| interval − agree_weighted | 0.50 | 7/10 | [-0.67, +1.67] | no |
| worstcase − agree_weighted | 0.21 | 7/10 | [-0.66, +1.08] | no |
| joint − agree_weighted | 0.18 | 6/10 | [-1.36, +1.72] | no |

**Reading:** agree_weighted vs hsrl_soft: no. Plan losses that beat agree_weighted by the rule: none.

## R2 published baseline: InML

| comparison | mean | up | ci95 | pass |
|---|---|---|---|---|
| inml − hsrl_soft | 0.37 | 6/10 | [-1.09, +1.83] | no |
| inml − supervised_soft | 0.98 | 5/10 | [-0.45, +2.40] | no |
| supported − inml | 0.65 | 5/10 | [-0.86, +2.15] | no |
| interval − inml | 0.79 | 7/10 | [-0.27, +1.84] | no |
| worstcase − inml | 0.50 | 6/10 | [-0.58, +1.58] | no |
| joint − inml | 0.47 | 6/10 | [-0.81, +1.76] | no |

**Reading:** inml vs hsrl_soft: no. Plan losses that beat inml by the rule: none.

## R3 term 2 (plan §5)

| comparison | mean | up | ci95 | pass |
|---|---|---|---|---|
| hsrl_soft_no_t2 − hsrl_soft | -0.32 | 3/10 | [-1.39, +0.74] | no |
| supported − hsrl_soft_no_t2 | 1.34 | 9/10 | [+0.16, +2.53] | PASS |
| supported_t2reg − supported | -0.52 | 2/10 | [-1.52, +0.48] | no |
| supported − hsrl_soft | 1.02 | 7/10 | [-0.23, +2.27] | no |
| hsrl_no_t2 − hsrl | 0.81 | 4/10 | [-1.25, +2.88] | no |

**Reading:** dropping term 2 alone: no. Supported ordering's vote certificate is credited beyond removing term 2. Term 2 kept as an unfiltered regulariser has no measurable effect (vs supported).

## R4 contradicted constraints (plan §6)

| metric | comparison | mean | up | ci95 | pass |
|---|---|---|---|---|---|
| precision at 70% coverage | drop_contradicted − hsrl_soft | 0.17 | 6/10 | [-0.41, +0.76] | no |
| precision at 70% coverage | drop_contradicted − drop_random | 0.26 | 6/10 | [-0.54, +1.07] | no |
| balanced accuracy | drop_contradicted − hsrl_soft | 0.61 | 6/10 | [-0.40, +1.62] | no |
| balanced accuracy | drop_contradicted − drop_random | 0.96 | 8/10 | [+0.15, +1.78] | no |

**Reading:** removing the contradicted constraints does not improve pseudo-label precision at matched coverage by the rule (vs both hsrl_soft and the random control).

Hinges kept per term (share of mined tuples, last Stage I epoch, mean over draws):

| config | term 1 kept (last epoch) | term 2 kept (last epoch) | term 3 kept (last epoch) |
|---|---|---|---|
| drop_contradicted | 1.000 | 0.893 | 1.000 |
| drop_random | 1.000 | 0.884 | 1.000 |

## R5 joint loss: exact counts vs LP relaxation (plan §7)

| comparison | mean | up | ci95 | pass |
|---|---|---|---|---|
| joint_relax − joint | 0.47 | 4/5 | [-0.57, +1.50] | no |

**Reading:** no measurable effect of the relaxation. Identical test predictions after Stage II: 0/5, after Stage III: 0/5. Stage I time per epoch, relaxation / exact: 0.64 (mean over draws).

## R6 shared pseudo-label threshold study (plan §5)

| tau | hsrl_soft | supported | comparison | mean | up | ci95 | pass | coverage / precision, hsrl_soft | coverage / precision, supported |
|---|---|---|---|---|---|---|---|---|---|
| 0.70 | 75.61 | 77.14 | supported_tau70 − hsrl_soft_tau70 | 1.53 | 8/10 | [+0.55, +2.51] | PASS | 62.5 / 92.8 | 64.4 / 93.1 |
| 0.85 | 76.80 | 77.82 | supported − hsrl_soft | 1.02 | 7/10 | [-0.23, +2.27] | no | 29.3 / 97.7 | 31.4 / 97.8 |
| 0.95 | 76.70 | 76.72 | supported_tau95 − hsrl_soft_tau95 | 0.02 | 3/10 | [-1.05, +1.09] | no | 3.7 / 99.9 | 4.7 / 99.6 |

**Reading:** the τ = 0.85 comparison is robust to τ (same sign at 0.70, 0.85 and 0.95). No τ is selected from these results; the paper's 0.85 stays the reported setting.

## R7 supported-order sampling (D50, plan §5)

| comparison | mean | up | ci95 | pass |
|---|---|---|---|---|
| sampled − hsrl_soft | -0.33 | 4/10 | [-1.52, +0.85] | no |
| sampled − supported | -1.35 | 3/10 | [-2.64, -0.06] | no |
| sampled_interval − sampled | 1.81 | 8/10 | [+0.00, +3.62] | PASS |
| sampled_interval − interval | 0.32 | 7/10 | [-0.67, +1.31] | no |
| sampled − hsrl_soft (precision at 70% coverage) | 0.47 | 8/10 | [-0.06, +1.00] | no |
| sampled − supported (precision at 70% coverage) | -0.33 | 4/10 | [-0.95, +0.29] | no |
| sampled_interval − sampled (precision at 70% coverage) | 0.02 | 4/10 | [-0.81, +0.86] | no |
| sampled_interval − interval (precision at 70% coverage) | -0.21 | 4/10 | [-0.64, +0.23] | no |

**Reading:** sampled − hsrl_soft: no; sampled − supported: no; sampled_interval − sampled: PASS; sampled_interval − interval: no. Anchors with a sampled tuple (last Stage I epoch): sampled 0.85, sampled_interval 0.85.

## Checks

| check | identical / runs |
|---|---|
| Stage II test predictions hsrl_soft_tau70 = hsrl_soft (τ 0.85) | 10/10 |
| Stage II test predictions hsrl_soft_tau95 = hsrl_soft (τ 0.85) | 10/10 |
| Stage II test predictions supported_tau70 = supported (τ 0.85) | 10/10 |
| Stage II test predictions supported_tau95 = supported (τ 0.85) | 10/10 |
| InML triplets enforced, apn (last epoch, mean) | 0.912 |
| InML triplets enforced, apc (last epoch, mean) | 0.908 |
| InML triplets enforced, anc (last epoch, mean) | 0.466 |
