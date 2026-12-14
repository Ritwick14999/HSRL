# Batch 15 (D48): can any protocol reproduce the paper's MHIST numbers?

Test accuracy in %, mean ± std over draws (n = runs found). A configuration matches the paper if its mean is within 2.0 points of the paper's (pre-registered, D48). '≥' = lower bound (run not logged per epoch).

| condition | protocol | HSRL | w/o Stage I | triplet only | supervised 10% | supervised 100% |
|---|---|---|---|---|---|---|
| official | official split, 10% of train (our protocol) | 77.6 ± 2.2 (n=5) ✗ | 73.7 ± 1.4 (n=5) ✗ | 78.3 ± 1.9 (n=5) ✗ | 76.7 ± 2.8 (n=5) | 84.5 ± 1.6 (n=5) ✓ |
| A_rs | random split, 10% of all images | 83.8 ± 2.0 (n=5) ✗ | 76.4 ± 1.5 (n=5) ✗ | 84.1 ± 1.1 (n=5) ✓ | 83.9 ± 1.2 (n=5) | 88.3 ± 0.8 (n=5) ✗ |
| B_rs | A_rs, epoch picked on the test set | 84.2 ± 1.8 (n=5) ✗ | 78.2 ± 0.9 (n=5) ✗ | 84.4 ± 1.1 (n=5) ✓ | ≥ 83.9 ± 1.2 (n=5) | ≥ 88.3 ± 0.8 (n=5) ✗ |
| C_rs | A_rs + test images in the unlabelled pool | 84.3 ± 1.9 (n=5) ✓ | 77.7 ± 1.1 (n=5) ✗ | 84.6 ± 1.2 (n=5) ✓ | 83.9 ± 1.2 (n=5) | 88.3 ± 0.8 (n=5) ✗ |
| A_off | official split, 10% of all images | 80.1 ± 2.5 (n=5) ✗ | 74.9 ± 0.9 (n=5) ✗ | 79.7 ± 2.5 (n=5) ✗ | 79.1 ± 2.4 (n=5) | 84.5 ± 1.6 (n=5) ✓ |
| C_off | A_off + test images in the unlabelled pool | 80.3 ± 2.6 (n=5) ✗ | 75.6 ± 1.7 (n=5) ✗ | 80.5 ± 2.4 (n=5) ✗ | 79.1 ± 2.4 (n=5) | 84.5 ± 1.6 (n=5) ✓ |
| paper | | 86.18 | 81.17 | 83.42 | – | 86.00 |

## Verdicts (pre-registered rule)

| condition | all runs in | verdict |
|---|---|---|
| official | yes | NO MATCH |
| A_rs | yes | NO MATCH |
| B_rs | yes | NO MATCH |
| C_rs | yes | HEADLINE ONLY (HSRL matches, ablations do not) |
| A_off | yes | NO MATCH |
| C_off | yes | NO MATCH |

Reading (rule 3): no tested protocol reproduces the paper's 10% table. Headline only (HSRL within the tolerance, ablations not): C_rs.

## Paired differences (accuracy points, same draw; mean, draws positive)

| condition | HSRL − w/o Stage I | HSRL − triplet only | supervised 100% − HSRL | HSRL − supervised 10% |
|---|---|---|---|---|
| official | +3.8 (5/5) | -0.7 (2/5) | +6.9 (5/5) | +0.8 (3/5) |
| A_rs | +7.3 (5/5) | -0.3 (2/5) | +4.5 (5/5) | -0.1 (2/5) |
| B_rs | +5.9 (5/5) | -0.3 (2/5) | +4.1 (5/5) | +0.3 (2/5) |
| C_rs | +6.6 (5/5) | -0.4 (1/5) | +4.0 (5/5) | +0.4 (3/5) |
| A_off | +5.3 (5/5) | +0.4 (2/5) | +4.3 (4/5) | +1.0 (4/5) |
| C_off | +4.8 (5/5) | -0.2 (2/5) | +4.1 (4/5) | +1.2 (4/5) |
| paper | +5.0 | +2.8 | −0.2 | – |

B_rs supervised values are final-epoch values (lower bounds), so B_rs differences involving them are approximate.

## Macro F1 (mean, %)

| condition | HSRL | w/o Stage I | triplet only | supervised 10% | supervised 100% |
|---|---|---|---|---|---|
| official | 75.4 | 70.5 | 75.7 | 74.9 | 83.0 |
| A_rs | 80.8 | 73.7 | 81.7 | 81.5 | 86.3 |
| B_rs | 80.9 | 74.4 | 81.9 | 81.5 | 86.3 |
| C_rs | 81.4 | 74.7 | 82.1 | 81.5 | 86.3 |
| A_off | 78.3 | 73.2 | 77.4 | 77.2 | 83.0 |
| C_off | 78.7 | 74.1 | 78.7 | 77.2 | 83.0 |
| paper | 83.98 | 75.65 | 80.48 | – | 84.10 |

## C runs: test images pseudo-labelled in Stage III (diagnostic only)

| run | share of test images accepted | their precision vs hidden labels | share of whole pool accepted |
|---|---|---|---|
| hsrl_all10_tr | 0.68 | 0.879 | 0.72 |
| hsrl_rs_tr | 0.73 | 0.908 | 0.73 |
| no_stage1_all10_tr | 0.26 | 0.958 | 0.30 |
| no_stage1_rs_tr | 0.32 | 0.949 | 0.33 |
| triplet_all10_tr | 0.72 | 0.872 | 0.76 |
| triplet_rs_tr | 0.77 | 0.896 | 0.77 |

## Checks: the transductive pool changes only Stage III

| check | identical / runs |
|---|---|
| Stage I weights hsrl_all10_tr = hsrl_all10 | 5/5 |
| Stage I weights hsrl_rs_tr = hsrl_rs | 5/5 |
| Stage I weights triplet_all10_tr = triplet_all10 | 5/5 |
| Stage I weights triplet_rs_tr = triplet_rs | 5/5 |
| Stage II test predictions hsrl_all10_tr = hsrl_all10 | 5/5 |
| Stage II test predictions hsrl_rs_tr = hsrl_rs | 5/5 |
| Stage II test predictions no_stage1_all10_tr = no_stage1_all10 | 5/5 |
| Stage II test predictions no_stage1_rs_tr = no_stage1_rs | 5/5 |
| Stage II test predictions triplet_all10_tr = triplet_all10 | 5/5 |
| Stage II test predictions triplet_rs_tr = triplet_rs | 5/5 |
