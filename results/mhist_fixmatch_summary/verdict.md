# D53: FixMatch with our backbone on MHIST (pre-registered readings)

Official test set (977 images), final model, paired by draw (10 draws). BA = balanced accuracy (points). Rule: mean ≥ +1.0 and higher in ≥ 8/10 draws. Recorded before running in ASSUMPTIONS.md (D53).

## Means over draws

| config | what | n | bal acc | acc | macro F1 | soft Brier | predicted SSA % |
|---|---|---|---|---|---|---|---|
| supervised | supervised, hard labels | 10 | 75.010 | 77.329 | 75.255 | 0.123 | 34.606 |
| supervised_soft | supervised, soft labels | 10 | 76.194 | 78.291 | 76.379 | 0.068 | 35.138 |
| hsrl | HSRL (paper settings) | 10 | 74.726 | 77.533 | 75.040 | 0.109 | 32.825 |
| hsrl_soft | HSRL, soft Stage II | 10 | 76.798 | 77.206 | 75.986 | 0.088 | 41.402 |
| pv_all | HSRL + pseudo-votes Stage III (D51) | 10 | 74.337 | 77.144 | 74.684 | 0.071 | 32.927 |
| supsoft_pv_all | supervised soft + pseudo-votes (D51) | 10 | 76.655 | 78.843 | 76.879 | 0.066 | 34.667 |
| fixmatch | FixMatch, our backbone (D53) | 10 | 78.264 | 80.993 | 78.943 | 0.119 | 32.190 |

Paper rows for reference (accuracy, macro F1; different backbone and, for HSRL, probably a different test set, see the 2026-11-10 review): FixMatch (paper Table 2, from Path-CLIP, ResNet-50): 70.5 / 69.1; HSRL (paper Table 2): 86.18 / 83.98.

## Paired comparisons

| comparison | BA mean | draws | ci95 | acc mean | verdict |
|---|---|---|---|---|---|
| fixmatch − supervised | 3.250 | 9/10 higher | [+0.76, +5.75] | 3.660 | PASS |
| fixmatch − supervised_soft | 2.070 | 7/10 higher | [-0.13, +4.27] | 2.700 | no |
| hsrl − fixmatch | -3.540 | 0/10 higher | [-5.18, -1.89] | -3.460 | no |
| hsrl_soft − fixmatch | -1.470 | 2/10 higher | [-2.75, -0.18] | -3.790 | no |
| pv_all − fixmatch | -3.930 | 0/10 higher | [-5.80, -2.05] | -3.850 | no |
| supsoft_pv_all − fixmatch | -1.610 | 4/10 higher | [-3.86, +0.64] | -2.150 | no |

**Reading:** fixmatch − supervised: PASS; fixmatch − supervised_soft: no; hsrl − fixmatch: no; hsrl_soft − fixmatch: no; pv_all − fixmatch: no; supsoft_pv_all − fixmatch: no. R1 (does FixMatch with our backbone beat supervised training?) is the first two rows; R2 (does HSRL beat FixMatch, as the paper's Table 2 claims?) the next two; R3 (pseudo-votes vs FixMatch) the last two.

## FixMatch training (mean over draws)

mask = share of pool images above τ = 0.95; pseudo1 = share of those pseudo-labelled SSA.

| step | loss_l | loss_u | mask | pseudo1 |
|---|---|---|---|---|
| 50.0000 | 0.3712 | 0.0179 | 0.0711 | 0.0010 |
| 100.0000 | 0.0685 | 0.0688 | 0.4225 | 0.0956 |
| 150.0000 | 0.0220 | 0.0996 | 0.6731 | 0.1808 |
| 200.0000 | 0.0179 | 0.1121 | 0.7359 | 0.2095 |
| 250.0000 | 0.0106 | 0.1107 | 0.7640 | 0.2141 |
| 300.0000 | 0.0101 | 0.1121 | 0.7831 | 0.2208 |
| 350.0000 | 0.0098 | 0.1118 | 0.7923 | 0.2111 |
| 400.0000 | 0.0081 | 0.1006 | 0.7994 | 0.2201 |
| 450.0000 | 0.0070 | 0.1018 | 0.8057 | 0.2308 |
| 500.0000 | 0.0060 | 0.1008 | 0.8190 | 0.2186 |
| 550.0000 | 0.0052 | 0.0943 | 0.8276 | 0.2241 |
| 600.0000 | 0.0044 | 0.0918 | 0.8309 | 0.2275 |
| 650.0000 | 0.0050 | 0.0924 | 0.8369 | 0.2288 |
| 700.0000 | 0.0048 | 0.0931 | 0.8409 | 0.2327 |
| 750.0000 | 0.0050 | 0.0829 | 0.8456 | 0.2295 |
| 800.0000 | 0.0042 | 0.0903 | 0.8463 | 0.2285 |
| 850.0000 | 0.0028 | 0.0787 | 0.8586 | 0.2312 |
| 900.0000 | 0.0035 | 0.0826 | 0.8629 | 0.2252 |
| 950.0000 | 0.0033 | 0.0857 | 0.8724 | 0.2277 |
| 1000.0000 | 0.0032 | 0.0826 | 0.8641 | 0.2286 |
| 1050.0000 | 0.0039 | 0.0807 | 0.8661 | 0.2290 |
| 1100.0000 | 0.0049 | 0.0801 | 0.8711 | 0.2366 |
| 1150.0000 | 0.0029 | 0.0754 | 0.8699 | 0.2312 |
| 1200.0000 | 0.0030 | 0.0788 | 0.8781 | 0.2386 |
| 1250.0000 | 0.0024 | 0.0790 | 0.8757 | 0.2332 |
| 1300.0000 | 0.0029 | 0.0739 | 0.8823 | 0.2323 |
| 1350.0000 | 0.0030 | 0.0729 | 0.8879 | 0.2339 |
| 1400.0000 | 0.0031 | 0.0745 | 0.8810 | 0.2357 |
| 1450.0000 | 0.0032 | 0.0743 | 0.8889 | 0.2350 |
| 1500.0000 | 0.0019 | 0.0706 | 0.8961 | 0.2343 |
| 1550.0000 | 0.0022 | 0.0699 | 0.8939 | 0.2330 |
| 1600.0000 | 0.0025 | 0.0672 | 0.8967 | 0.2349 |
| 1650.0000 | 0.0024 | 0.0707 | 0.8965 | 0.2421 |
| 1700.0000 | 0.0025 | 0.0671 | 0.9053 | 0.2384 |
| 1750.0000 | 0.0020 | 0.0696 | 0.9024 | 0.2360 |
| 1800.0000 | 0.0021 | 0.0604 | 0.9021 | 0.2381 |
