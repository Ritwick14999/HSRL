# HSRL on Gleason2019 and MHIST: main grid, deviation experiments and tuple census

Run 2026-10-20 to 25. 348 training runs (plus one reproducibility check), and 510 frozen-feature pilot runs, all
completed. Batch 2 (§5) added 2026-10-21; batch 3 (§6 soft-label baselines, §7 pseudo-label precision vs coverage)
added 2026-10-22; batch 4 (§8 Map1-bias test) added 2026-10-23. The overnight batch (§9 exploratory interval-loss
pilot, §10 Map4 reader swap, §11 1024 px tiles) was added 2026-10-25. Code, configs and every choice not fixed by the
paper: [ASSUMPTIONS.md](../ASSUMPTIONS.md) (decisions D1–D38, choices A1–A7). Batch-4 tables:
[excl_r1_summary/class_shift.md](excl_r1_summary/class_shift.md), [excl_r1_summary/report.md](excl_r1_summary/report.md).
Overnight tables: [pilot_frozen/report.md](pilot_frozen/report.md), [pilot_frozen_robust/report.md](pilot_frozen_robust/report.md),
[pilot_frozen_excl_r1/report.md](pilot_frozen_excl_r1/report.md), [reader_swap_summary/class_shift.md](reader_swap_summary/class_shift.md),
[p1024_summary/report.md](p1024_summary/report.md).
Detailed tables: [main_summary/report.md](main_summary/report.md), [deviations_summary/report.md](deviations_summary/report.md),
[census_summary/report.md](census_summary/report.md), [budget_summary/report.md](budget_summary/report.md),
[census_summary_s1e60/report.md](census_summary_s1e60/report.md), [soft_summary/report.md](soft_summary/report.md),
[pseudo_coverage/report.md](pseudo_coverage/report.md).

## Setup in brief
- **Data.** Gleason2019 training cores, p512 tiles resized to 224 px, label set `labels_benign-drop`.
  Binary task: G3 vs G4/5. A patch is kept if >= 3 pathologists give a valid G3/G4/5 label.
- **Folds.** 3 folds grouped by slide; test slides are {001,003}, {002,005}, {006,007}.
- **Labelled set.** 10% of each fold's training patches (~490 patches). Stage III uses the vote-filtered unlabelled pool
  (~4,500 patches), the same for every method.
- **Configs.** Supervised-only; HSRL original (Eq. 5, α=1, β=0.5, γ=0.5, 30 / 5 / 10 epochs, τ=0.85); HSRL without term 2;
  HSRL without Stage I (paper Table 4 ablation). 5 seeds × 3 folds each, so 15 runs per config.
- **Seeds.** Seeds vary initialisation, sampling, augmentation and mining. The labelled subset is fixed per fold.
- **Metrics.** Test metrics on non-tie patches. "Unanimous" = all readers agree; "split" = the readers disagree.
- **Statistical caveat.** The 15 runs per config share only 3 test-slide sets. Per-fold results and "folds agreeing in
  sign" are the conservative view; the t-intervals over 15 pairs are optimistic.

---

## 1. Main results (paper protocol)

### 1.1 Final test metrics, mean ± std over 15 runs

| config | acc | bal acc | macro F1 | AUROC | Brier ↓ | acc unanimous | acc split |
|---|---|---|---|---|---|---|---|
| Supervised-only | 0.793 ± 0.021 | 0.781 ± 0.026 | 0.779 ± 0.022 | 0.865 ± 0.022 | 0.171 ± 0.019 | 0.846 ± 0.020 | **0.662 ± 0.028** |
| HSRL original | 0.795 ± 0.014 | 0.773 ± 0.022 | 0.777 ± 0.018 | 0.870 ± 0.013 | 0.160 ± 0.019 | 0.853 ± 0.014 | 0.652 ± 0.026 |
| HSRL without term 2 | **0.802 ± 0.024** | **0.782 ± 0.026** | **0.786 ± 0.024** | **0.876 ± 0.021** | **0.158 ± 0.021** | **0.861 ± 0.021** | 0.656 ± 0.028 |
| HSRL without Stage I | 0.768 ± 0.020 | 0.747 ± 0.029 | 0.747 ± 0.025 | 0.844 ± 0.011 | 0.165 ± 0.015 | 0.823 ± 0.022 | 0.632 ± 0.034 |

Per fold (mean ± std over 5 seeds):

| config | fold 0 acc / bal acc | fold 1 acc / bal acc | fold 2 acc / bal acc |
|---|---|---|---|
| Supervised-only | 0.784 / 0.761 | 0.820 / 0.814 | 0.775 / 0.768 |
| HSRL original | 0.787 / 0.749 | 0.813 / 0.794 | 0.786 / 0.777 |
| HSRL without term 2 | 0.790 / 0.763 | 0.833 / 0.816 | 0.784 / 0.767 |
| HSRL without Stage I | 0.764 / 0.718 | 0.792 / 0.778 | 0.749 / 0.744 |

Differences between folds (up to 4.9 accuracy points for one config) are larger than any difference between methods.
Within a fold, the seed-to-seed std is 0.2–1.2 points for accuracy and 0.6–2.6 points for balanced accuracy.

### 1.2 Paired differences (same fold and seed; 15 pairs)

| comparison | Δ acc | Δ bal acc | Δ AUROC | Δ Brier | Δ acc split | consistent across folds? |
|---|---|---|---|---|---|---|
| HSRL − supervised | +0.002 [−0.004, 0.008] | −0.007 [−0.017, 0.002] | +0.006 [−0.003, 0.014] | **−0.011 [−0.016, −0.007]** | −0.010 [−0.022, 0.002] | only Brier (better in 15/15 pairs, 3/3 folds) |
| HSRL − without term 2 | −0.007 [−0.015, 0.000] | −0.009 [−0.020, 0.002] | −0.006 [−0.014, 0.002] | +0.002 | −0.004 | no (fold 2 reverses) |
| HSRL − without Stage I | **+0.027 [0.021, 0.033]** | **+0.026 [0.018, 0.035]** | **+0.026 [0.021, 0.031]** | −0.005 | **+0.020 [0.009, 0.031]** | yes: 15/15 pairs, 3/3 folds |
| without term 2 − supervised | **+0.009 [0.004, 0.015]** | +0.001 [−0.005, 0.008] | **+0.012 [0.006, 0.017]** | **−0.013 [−0.018, −0.008]** | −0.006 | acc, AUROC, Brier: 3/3 folds |
| without Stage I − supervised | **−0.025** | **−0.034** | **−0.021** | −0.006 | **−0.030** | yes, 3/3 folds |

Brackets are 95% t-intervals over the 15 pairs, which are optimistic. Bold = interval excludes 0.

**Reading.**
- **HSRL original does not beat supervised-only** on accuracy, balanced accuracy, AUROC or split-vote accuracy. Its only
  consistent gain is calibration (Brier −0.011).
- **Stage I matters inside HSRL.** Removing it costs about 2.7 points everywhere, as in the paper's ablation (paper: −5.0
  acc on MHIST). But "HSRL without Stage I" is not the supervised baseline: it trains a linear classifier on frozen
  ImageNet features. End-to-end supervised fine-tuning on the same 10% recovers all of that gap.
- **Removing term 2 does not hurt** and is slightly better on average. That is not consistent across folds, though: fold 2
  favours HSRL original, which is also the only fold where HSRL original escapes the collapse (§2).
- **Split-vote patches stay hard for every method.** Accuracy is about 0.65 on split-vote patches against about 0.85 on
  unanimous ones. No method narrows that gap.

### 1.3 Before vs after Stage III (paired within run, 15 runs per config)

| config | acc before → after | bal acc before → after | split-vote acc before → after | unanimous acc before → after |
|---|---|---|---|---|
| HSRL original | 0.775 → 0.795 (+0.020, 15/15 runs up) | 0.758 → 0.773 (+0.015) | 0.644 → 0.652 (+0.008, 8/15 up) | 0.828 → 0.853 (+0.025, 15/15) |
| HSRL without term 2 | 0.792 → 0.802 (+0.010) | 0.776 → 0.782 (+0.006) | 0.652 → 0.656 (+0.003, 9/15) | 0.848 → 0.861 (+0.013) |
| HSRL without Stage I | 0.742 → 0.768 (+0.026) | 0.717 → 0.747 (+0.030) | 0.600 → 0.632 (+0.033, 15/15) | 0.799 → 0.823 (+0.024) |

Stage III gives a consistent but small gain, and almost all of it is on unanimous patches. For HSRL original most of
the gain comes from fold 1 (+4.0 acc, against +0.8 on fold 0 and +1.2 on fold 2). The weaker the Stage II model, the
more Stage III helps. Values for every run: [main_summary/per_run_before_after_stage3.csv](main_summary/per_run_before_after_stage3.csv)
and the "Every run" table in [main_summary/report.md](main_summary/report.md).

### 1.4 Stage III pseudo-labels (τ = 0.85, checked against hidden majority labels)

| config | coverage | precision | precision, unanimous | precision, split |
|---|---|---|---|---|
| HSRL original | 0.596 ± 0.196 (fold 0: 0.62, fold 1: 0.36, fold 2: 0.81) | 0.923 ± 0.012 | 0.958 | 0.796 |
| HSRL without term 2 | 0.795 ± 0.032 | 0.897 ± 0.013 | 0.941 | 0.775 |
| HSRL without Stage I | 0.290 ± 0.049 | 0.932 ± 0.007 | 0.968 | 0.753 |

No run came near zero coverage (minimum 0.21, without Stage I on fold 1), and no flag was raised. Coverage and precision
trade off as expected. The coverage of HSRL original swings with the collapse state of Stage I: 0.49 when Stage I stays
collapsed against 0.81 when it escapes (§2).

### 1.5 t-SNE (fold 0, seed 0, test patches)

![t-SNE by majority label](REPORT_figures/tsne_f0s0_label.png)
![t-SNE by vote fraction](REPORT_figures/tsne_f0s0_q.png)

Silhouette (cosine, in the original space):
- **Backbone f:** supervised 0.156, HSRL 0.094, without term 2 0.110, without Stage I 0.044.
- **Projection z:** HSRL 0.386 after Stage I and 0.418 at the end; without term 2 0.363 and 0.376.

HSRL original's projection lies on an almost one-dimensional curve, ordered from G3 to G4/5. So the collapse (§2) is
dimensional as well as in scale. The run without term 2 escaped and forms two lobes. Split-vote patches (q near 0.5)
sit between the classes in every representation. The classes separate better in the projection space than in the
backbone, but the classifier uses the backbone.

---

## 2. Stage I collapse (paper protocol)

![Spread per epoch](REPORT_figures/spread_all_runs.png)

Spread = mean pairwise squared distance of the projection embeddings on a fixed 512-patch val subset. Before training it
is s0 ≈ 0.6–0.8.

| config | fold 0 | fold 1 | fold 2 |
|---|---|---|---|
| HSRL original | collapses; never rises in 30 epochs (0/5) | collapses; never rises (0/5) | shrinks to 0.09·s0, then rises at epochs 16–18 (5/5) |
| HSRL without term 2 | collapses; rises at epochs 17–20 (5/5) | collapses; rises at epochs 22–29 (5/5) | shrinks to 0.13·s0, then rises at epoch 10 (5/5) |

"Rises" = spread exceeds 0.5·s0 after its minimum. Note on the fold-2 numbers without term 2: the minimum never fell below
the 0.1·s0 collapse threshold (A3.3). The aggregate tables therefore list those 5 runs as "not collapsed", but the curve
shape is the same.

- **While collapsed** (HSRL original, folds 0–1), all three hinges are active on 100% of tuples in every epoch. The loss
  sits near its collapse value of α + β + γ = 2, and the norm of the mean embedding reaches about 0.99.
- **kNN accuracy keeps improving anyway** (k=5, on val): balanced accuracy goes from 0.60 to 0.82 ± 0.03 at the end. The
  class order survives inside the shrunken region of the sphere.
- **Escape is decided by the fold, not the seed.** All 5 seeds of a fold behave the same way, so the labelled set
  (~490 patches) and the backbone's starting geometry determine whether Stage I escapes. Removing term 2 makes escape
  earlier and universal.
- **Hypothesis, not tested:** in a binary task, n and c belong to the same class. Term 2 (d_nc > d_ap + β) then asks
  same-class pairs to be far apart, while terms 1 and 3 (through d_ap) ask same-class pairs to be close.
- **Effect on results.** On the escaped fold 2, HSRL original's pseudo-label coverage is 0.81, against 0.36–0.62 on the
  collapsed folds. That fold is also the only one where HSRL original beats the run without term 2.

---

## 3. Deviation experiments: NOT the paper's protocol

Fold 0, seeds 0–2, saved in `results/deviations/`. Each is compared with the matching fold-0 main runs (same seeds).

| config | escape (spread > 0.5·s0) | acc | bal acc | AUROC | acc split | coverage / precision |
|---|---|---|---|---|---|---|
| HSRL original, 30 ep (main) | 0/3 | 0.788 ± 0.006 | 0.751 ± 0.007 | 0.857 | 0.624 | 0.62 / 0.926 |
| **(a) HSRL original, Stage I 60 ep** | **3/3, epochs 30, 34, 32** | **0.799 ± 0.004** | **0.778 ± 0.011** | **0.866** | **0.653** | 0.80 / 0.902 |
| without term 2, 30 ep (main) | 3/3, epoch 18 | 0.787 ± 0.006 | 0.763 ± 0.009 | 0.856 | 0.639 | 0.79 / 0.899 |
| (b) without term 2, Stage I 60 ep | 3/3, epoch 18 | 0.792 ± 0.005 | 0.758 ± 0.008 | 0.861 | 0.626 | 0.81 / 0.904 |
| (c) HSRL original, boundary c-rule, 30 ep | 1/3 (epoch 27) | 0.792 ± 0.018 | 0.758 ± 0.027 | 0.858 | 0.628 | 0.61 / 0.927 |

Paired differences, 3 pairs each:
- (a) − 30-epoch HSRL: acc +0.011, bal acc +0.027 (3/3 seeds), split acc +0.029 (2/3).
- (a) − (b): bal acc +0.021 (3/3), acc +0.007 (3/3).
- (b) − 30-epoch without term 2: within ±0.006 everywhere.
- (c) − 30-epoch HSRL: about +0.005, high variance (1/3 seeds better).

**Reading.**
- **(a) Yes, HSRL original escapes when given more epochs:** at epochs 30–34, about 14 epochs later than the run without
  term 2. After escaping, the hinges mostly switch off. Final active fractions: term 1 0.07, term 2 0.60, term 3 0.02.
- **The 60-epoch HSRL original is the best fold-0 configuration** in this study: bal acc 0.778 against supervised-only's
  0.763 on the same seeds. It is also the only setting where term 2 appears to help (+2.1 bal acc over its matched control).
  This is 3 seeds on one fold, so treat it as a lead for the multi-fold check, not a result.
  **Superseded by §5:** with 5 seeds on all 3 folds, the term-2 advantage disappears (+0.003 bal acc). Against the
  budget-matched supervised control the gain is +0.003 bal acc and +0.009 acc.
- **(b) Extra epochs change nothing** for the run without term 2, which has already escaped by epoch 18.
- **(c) The boundary c-rule** delays the collapse slightly (minimum spread 0.063 against 0.025) and escapes in 1 of 3 seeds.
  It has no consistent effect on results.

---

## 4. Tuple census (HSRL original, all 3 folds × 5 seeds)

The linked verdict uses each reader's identity across patches; pairs with fewer than 3 shared readers are skipped.
The counts-only verdict uses only q and assumes a common reader panel, which Gleason does not strictly have.

### 4.1 Do HSRL's implied orderings hold in the annotations?

Mined tuples at epoch 29 (mean over 15 runs; random tuple set A gives the same pattern per fold):

| term | ordering | counts-only: certified / contradicted / undecided | linked: supported / violated / tie | skipped (< 3 shared readers) |
|---|---|---|---|---|
| 1 | s_ap > s_an | 95.0 / 0.0 / 5.0% | 94.8 / 1.6 / 3.6% | 25.5% |
| 2 | s_ap > s_nc | 34.9 / 26.4 / 38.7% | 36.7 / 28.4 / 35.0% | 28.8% |
| 3 | s_ap > s_ac | 95.2 / 0.0 / 4.8% | 95.2 / 1.8 / 3.0% | 25.5% |

- **Terms 1 and 3 match the annotations** in about 95% of tuples.
- **Term 2's ordering is violated in about 28% of tuples and a tie in about 35%.** n and c share a majority class, so the
  readers give no basis for s_ap > s_nc. While Stage I is collapsed, every tuple's hinge is active, so all of these
  tuples produce gradient.
- **Counts-only vs linked agree well.** Certified orderings are linked-violated in only 0.3–1.1% of tuples; contradicted
  ones are linked-violated in 75–84%. So the common-panel caveat costs little here.
- **Of counts-only "undecided" tuples, 13–28% turn out linked-violated** (varies by fold and term).
- **Mined tuples look like random ones** (set A vs set B), so the embedding-based mining does not seek out
  annotation-violating tuples.

### 4.2 Are wrong-but-confident pseudo-labels concentrated near violated or undecided tuples?

**Core level (primary).** For each core: the pseudo-label error rate, against the mean violation (or counts-undecided)
rate of that core's labelled patches. Spearman correlation over cores with >= 5 accepted patches; 15 runs, 74–118 cores each.

| tuple status | raw ρ (runs with p < 0.05) | partial ρ, controlling for the core's split-vote share (runs with p < 0.05) |
|---|---|---|
| linked-violated rate | 0.17 ± 0.10 (6/15); fold 0 0.24, fold 1 0.18, fold 2 0.08 | −0.04 ± 0.10 (0/15) |
| counts-undecided rate | 0.35 ± 0.11 (14/15); fold 0 0.23, fold 1 0.45, fold 2 0.37 | 0.06 ± 0.06 (0/15) |

**Patch level (secondary).** AUROC of the 5 nearest labelled neighbours' violation rate for predicting a wrong pseudo-label:
0.61 ± 0.03 overall, 0.66 within unanimous patches, 0.47 within split-vote patches. For the undecided rate: 0.59 / 0.64 / 0.48.
Pseudo-label error rate: 4.2% on unanimous patches vs 20.4% on split-vote patches.

**Answer: no independent concentration.** Pseudo-label errors do cluster in cores whose labelled patches sit in
violated or undecided tuples, especially undecided ones. But in all 15 runs that association disappears once the core's
share of split-vote patches is controlled for. Both quantities reflect how ambiguous a core is to its readers; the tuple
verdicts add no explanatory power beyond that. At patch level the neighbour signal only appears among unanimous patches,
and is absent or reversed among split-vote patches.

---

## 5. Batch 2: 30-epoch protocol vs 60-epoch Stage I and a budget-matched supervised control (DEVIATIONS)

**Everything in this section except the 30-epoch rows is a deviation from the paper's protocol** (D22–D24).
- **60-epoch HSRL runs:** Stage I 60 epochs instead of 30; Stage II 5 epochs and Stage III 10 epochs are unchanged.
- **Budget-matched control (`supervised_e65`):** supervised-only for 65 epochs (60 + 5), at the same lr 1e-4.
- **Coverage:** 5 seeds × 3 folds per config, paired with the 30-epoch runs on the same (fold, seed).
- **Reproducibility check:** the 60-epoch HSRL runs reproduce the 30-epoch runs' tuple logs exactly at epochs 0 and 29
  (identical census tables). Training is deterministic, so differences come only from the extra epochs.

### 5.1 Side by side: final test metrics, mean ± std over 15 runs

| config | protocol | acc | bal acc | AUROC | Brier ↓ | acc unanimous | acc split |
|---|---|---|---|---|---|---|---|
| Supervised-only, 35 ep | paper-matched baseline | 0.793 ± 0.021 | 0.781 ± 0.026 | 0.865 ± 0.022 | 0.171 ± 0.019 | 0.846 | 0.662 |
| Supervised-only, 65 ep | **deviation** (budget control) | 0.795 ± 0.020 | 0.786 ± 0.023 | 0.869 ± 0.023 | 0.171 ± 0.019 | 0.847 | **0.665** |
| HSRL original, Stage I 30 ep | paper | 0.795 ± 0.014 | 0.773 ± 0.022 | 0.870 ± 0.013 | 0.160 ± 0.019 | 0.853 | 0.652 |
| HSRL original, Stage I 60 ep | **deviation** | **0.804 ± 0.018** | **0.789 ± 0.024** | 0.878 ± 0.021 | 0.160 ± 0.018 | 0.862 | 0.661 |
| HSRL without term 2, Stage I 30 ep | paper ablation | 0.802 ± 0.024 | 0.782 ± 0.026 | 0.876 ± 0.021 | **0.158 ± 0.021** | 0.861 | 0.656 |
| HSRL without term 2, Stage I 60 ep | **deviation** | **0.804 ± 0.022** | 0.786 ± 0.031 | **0.879 ± 0.022** | 0.160 ± 0.019 | 0.862 | 0.659 |

Balanced accuracy per fold (mean over 5 seeds):

| config | fold 0 | fold 1 | fold 2 |
|---|---|---|---|
| Supervised-only, 35 / 65 ep | 0.761 / 0.764 | 0.814 / 0.816 | 0.768 / 0.777 |
| HSRL original, 30 / 60 ep | 0.749 / 0.769 | 0.794 / 0.819 | 0.777 / 0.779 |
| HSRL without term 2, 30 / 60 ep | 0.763 / 0.759 | 0.816 / 0.825 | 0.767 / 0.773 |

### 5.2 Paired differences (same fold and seed, 15 pairs; 95% t-interval, optimistic, see setup)

| comparison | Δ acc | Δ bal acc | Δ AUROC | Δ Brier | Δ acc split | pairs better (bal acc) | folds agreeing in sign (bal acc) |
|---|---|---|---|---|---|---|---|
| HSRL original: 60 − 30 ep | **+0.009 [0.005, 0.013]** | **+0.016 [0.006, 0.025]** | +0.008 [0.000, 0.016] | −0.000 | +0.008 [−0.005, 0.022] | 13/15 | 3/3 (f0 +0.020, f1 +0.025, f2 +0.002) |
| without term 2: 60 − 30 ep | +0.001 | +0.004 [−0.005, 0.012] | +0.003 | +0.001 | +0.003 | 8/15 | 2/3 |
| Supervised: 65 − 35 ep | +0.002 | +0.005 [−0.001, 0.011] | +0.004 | −0.000 | +0.003 | 10/15 | 3/3 |
| **HSRL 60 ep − supervised 65 ep (fair budget)** | **+0.009 [0.003, 0.016]** | +0.003 [−0.004, 0.010] | **+0.009 [0.003, 0.015]** | **−0.011 [−0.016, −0.007]** | −0.005 [−0.019, 0.010] | 8/15 | 3/3, but each fold under +0.006 |
| without term 2 60 ep − supervised 65 ep | **+0.009 [0.003, 0.015]** | +0.000 [−0.008, 0.008] | **+0.010 [0.006, 0.014]** | **−0.011 [−0.016, −0.007]** | −0.007 [−0.021, 0.007] | 8/15 | 1/3 |
| HSRL 60 ep − without term 2 60 ep | +0.001 [−0.006, 0.007] | +0.003 [−0.005, 0.012] | −0.001 | +0.000 | +0.002 | 8/15 | 2/3 (f0 +0.010, f1 −0.007, f2 +0.006) |

Bold = interval excludes 0. For accuracy, AUROC and Brier, both 60-epoch HSRL variants beat the budget-matched control
on all 3 folds.

### 5.3 Collapse and escape with 60 Stage I epochs

![Spread, 60 epochs](REPORT_figures/spread_s1e60.png)

| config | fold 0 | fold 1 | fold 2 | final spread | final kNN-5 bal acc (val) |
|---|---|---|---|---|---|
| HSRL original, 60 ep | escapes 5/5, epochs 30–35 | escapes 5/5, epochs 40–57 | escapes 5/5, epochs 16–18 | 1.41 ± 0.34 | 0.833 ± 0.033 |
| without term 2, 60 ep | escapes 5/5, epochs 17–20 | escapes 5/5, epochs 22–29 | rises at epoch 10 (5/5) | 1.73 ± 0.09 | 0.843 ± 0.013 |

- **With 60 epochs every HSRL-original run escapes**, but always later than its without-term-2 counterpart: about 14
  epochs later on fold 0 (range 12–16), 24 on fold 1 (18–28) and 7 on fold 2 (6–8), in paired seeds.
- **On fold 1 the escape is late.** One seed escapes at epoch 57, so it trains only 3 epochs after leaving the collapsed
  state. A 60-epoch budget is borderline there.
- **After escape most hinges switch off.** Final active fractions for HSRL original at 60 epochs: term 1 0.18, term 2 0.49,
  term 3 0.07. Term 2 stays the most active, consistent with it opposing same-class compactness.

### 5.4 Before vs after Stage III, 60-epoch runs (paired within run)

| config | acc before → after | bal acc before → after | split acc Δ | unanimous acc Δ |
|---|---|---|---|---|
| HSRL original, 60 ep | +0.011 (15/15 runs up) | +0.005 (11/15) | −0.001 (6/15 up) | +0.016 (15/15) |
| without term 2, 60 ep | +0.009 (13/15) | +0.004 (10/15) | −0.001 (3/15 up) | +0.013 (13/15) |

For comparison, at 30 epochs HSRL original gained +0.020 acc from Stage III. Once Stage I has escaped, the Stage II model
is better and Stage III adds less. As at 30 epochs, Stage III helps unanimous patches and leaves split-vote accuracy
unchanged. Values for every run: the "Every run" table in [budget_summary/report.md](budget_summary/report.md).

### 5.5 Pseudo-labels with 60 epochs

| config | coverage | precision | precision unanimous | precision split |
|---|---|---|---|---|
| HSRL original, 30 ep | 0.596 ± 0.196 | 0.923 | 0.958 | 0.796 |
| HSRL original, 60 ep | 0.796 ± 0.043 | 0.902 | 0.942 | 0.796 |
| without term 2, 60 ep | 0.815 ± 0.024 | 0.899 | 0.941 | 0.788 |

After escape, coverage rises to about 0.80 and becomes stable across folds. Precision drops by about 2 points, which is the
expected trade-off at a fixed τ.

### 5.6 Census on the 60-epoch HSRL runs ([census_summary_s1e60/report.md](census_summary_s1e60/report.md))

- **Orderings:** unchanged from §4.1 at every logged epoch (0, 29, 59). Terms 1 and 3 are linked-supported in about 95%
  of tuples. At epoch 59, term 2 is 29.0% violated and 33.8% tie.
- **Core level (primary).** Violation rate: raw ρ = 0.22 ± 0.11 (8/15 runs p < 0.05); partial ρ controlling for split-vote
  share = 0.03 ± 0.11 (0/15). Counts-undecided rate: raw ρ = 0.42 ± 0.09 (15/15); partial ρ = 0.14 ± 0.11 (**5/15**,
  mainly fold 1, partial ρ 0.25 ± 0.08).
- **Patch level (secondary).** Neighbour violation-rate AUROC 0.56 ± 0.04 (unanimous 0.61, split-vote 0.45);
  undecided-rate AUROC 0.61 ± 0.03.
- **Reading.** As at 30 epochs, linked violations add nothing beyond core ambiguity. For counts-undecided tuples a weak
  residual association appears in a third of the runs, mostly on fold 1, where Stage I escapes latest. This is an
  observation, not a robust effect.

### 5.7 Reading of batch 2
1. **Longer Stage I helps HSRL original** (+1.6 bal acc, +0.9 acc, consistent in sign on all folds) **because it lets the
   collapse escape.** It does not help the variant without term 2, which already escapes within 30 epochs. A longer
   supervised schedule also barely changes supervised-only (+0.5 bal acc).
2. **At a matched budget, HSRL is not better on balanced accuracy** (+0.003, interval includes 0, under 0.6 points on every
   fold). It is consistently but modestly better on accuracy (+0.9) and AUROC (+0.9), and clearly better calibrated
   (Brier −0.011, all folds). Split-vote accuracy is no better (−0.5).
3. **Term 2 makes no measurable difference once both variants have escaped** (60 vs 60: +0.3 bal acc, folds disagree in
   sign). Its main observable effect is delaying escape. The fold-0 three-seed lead in §3 did not survive more seeds and folds.

---

## 6. Batch 3: soft-label baselines (supervisor's plan §7)

All configs are 5 seeds × 3 folds, in `results/soft/` (D25).
- **Soft targets** are (1 − q, q), computed from the linked votes of labelled training patches only.
- **Same labelled patches** as the hard-target runs: ties stay excluded (A5.1). So soft and hard runs differ only in the target.
- **Peterson-style:** supervised-only with soft targets, no structural training.
- **HSRL soft:** soft targets in Stage II only, with majority-label tuples in Stage I. Stage III is unchanged: hard labelled
  targets plus hard pseudo-labels.
- **Stage I reuse:** the HSRL soft runs reuse the Stage I checkpoint of the hard-target run with the same fold, seed and
  schedule. Stage I is therefore identical, and each soft–hard pair differs only from Stage II on. The check: re-running a
  hard-target run from its own checkpoint reproduced every prediction exactly (A5.3).
- **Labels:** the 35-epoch supervised and 30-epoch HSRL hard rows are the paper-protocol baselines. All 65-epoch and
  60-epoch rows are **deviations** (D22–D23). Soft targets in HSRL are themselves a change to the paper.

### 6.1 Final test metrics, mean ± std over 15 runs

| config | budget | acc | bal acc | AUROC | Brier ↓ | acc unanimous | acc split |
|---|---|---|---|---|---|---|---|
| Supervised, hard | 35 ep | 0.793 ± 0.021 | 0.781 ± 0.026 | 0.865 ± 0.022 | 0.171 ± 0.019 | 0.846 | 0.662 |
| **Supervised, soft (Peterson)** | 35 ep | 0.799 ± 0.023 | 0.781 ± 0.026 | 0.873 ± 0.020 | **0.142 ± 0.016** | 0.857 | 0.655 |
| Supervised, hard | 65 ep (dev.) | 0.795 ± 0.020 | 0.786 ± 0.023 | 0.869 ± 0.023 | 0.171 ± 0.019 | 0.847 | **0.665** |
| **Supervised, soft (Peterson)** | 65 ep (dev.) | 0.799 ± 0.024 | 0.786 ± 0.027 | 0.872 ± 0.021 | **0.142 ± 0.015** | 0.857 | 0.656 |
| HSRL, hard Stage II | 30 ep | 0.795 ± 0.014 | 0.773 ± 0.022 | 0.870 ± 0.013 | 0.160 ± 0.019 | 0.853 | 0.652 |
| HSRL, soft Stage II | 30 ep | 0.794 ± 0.016 | 0.762 ± 0.024 | 0.870 ± 0.011 | 0.158 ± 0.018 | 0.858 | 0.635 |
| HSRL, hard Stage II | 60 ep (dev.) | 0.804 ± 0.018 | **0.789 ± 0.024** | **0.878 ± 0.021** | 0.160 ± 0.018 | 0.862 | 0.661 |
| HSRL, soft Stage II | 60 ep (dev.) | **0.807 ± 0.021** | 0.780 ± 0.026 | 0.875 ± 0.021 | 0.156 ± 0.019 | **0.871** | 0.647 |

### 6.2 Paired differences vs the matching hard-target runs (same fold and seed, 15 pairs)

| comparison | Δ acc | Δ bal acc | Δ AUROC | Δ Brier | Δ acc split | consistent across folds? |
|---|---|---|---|---|---|---|
| Supervised soft − hard, 35 ep | **+0.006 [0.003, 0.010]** | +0.001 [−0.006, 0.007] | **+0.009 [0.002, 0.015]** | **−0.029 [−0.032, −0.026]** | −0.007 [−0.017, 0.002] | Brier 15/15 pairs, 3/3 folds; acc 3/3 folds |
| Supervised soft − hard, 65 ep | +0.004 [−0.002, 0.011] | +0.000 [−0.007, 0.007] | +0.003 | **−0.029 [−0.033, −0.024]** | −0.010 [−0.020, 0.001] | Brier 15/15, 3/3 folds |
| HSRL soft − hard Stage II, 30 ep | −0.001 [−0.006, 0.004] | **−0.011 [−0.019, −0.003]** | −0.000 | −0.002 | **−0.017 [−0.031, −0.003]** | bal acc lower on 3/3 folds (2/15 pairs better) |
| HSRL soft − hard Stage II, 60 ep | +0.002 [−0.003, 0.008] | **−0.009 [−0.016, −0.002]** | −0.003 | −0.004 [−0.008, 0.000] | −0.014 [−0.028, 0.000] | bal acc lower on 3/3 folds (3/15 better) |

Same comparison measured right after Stage II, before Stage III, which is where the soft targets act:

| comparison (Stage II model) | Δ acc | Δ bal acc | Δ Brier | Δ acc split | Δ acc unanimous |
|---|---|---|---|---|---|
| HSRL soft − hard, 30 ep | +0.000 | **−0.013 [−0.016, −0.009]** (0/15 better) | **−0.010 [−0.017, −0.004]** | **−0.023 [−0.033, −0.013]** (0/15) | **+0.009 [0.004, 0.014]** |
| HSRL soft − hard, 60 ep | +0.003 | **−0.010 [−0.016, −0.004]** | **−0.021 [−0.024, −0.018]** (15/15) | **−0.020 [−0.031, −0.009]** | **+0.013 [0.008, 0.017]** |

Method comparison under soft targets:
- **HSRL soft 30 ep − Peterson 35 ep:** bal acc −0.019 [−0.031, −0.007], Brier +0.016 (worse), split acc −0.020. All 3 folds agree.
- **HSRL soft 60 ep − Peterson 65 ep:** acc +0.007 [0.002, 0.013] (13/15, 3/3 folds), bal acc −0.006 [−0.013, 0.001],
  Brier +0.014 (worse in 15/15).

### 6.3 Why soft targets lower balanced accuracy: a shift toward G4/5

Per-class recall on test (non-tie; true G4/5 rate 0.624). HSRL rows are the Stage II model; supervised rows are final.

| config | predicted G4/5 rate | G3 recall | G4/5 recall |
|---|---|---|---|
| Supervised hard / soft (35 ep) | 0.621 / 0.643 | 0.730 / 0.709 | 0.832 / 0.854 |
| HSRL hard / soft, 30 ep | 0.632 / **0.682** | 0.690 / **0.625** | 0.826 / 0.866 |
| HSRL hard / soft, 60 ep | 0.609 / **0.661** | 0.747 / **0.682** | 0.822 / 0.867 |

The cause is in the labelled soft targets. In every fold, 43–56% of labelled G3-majority patches carry at least one G4/5
vote (mean q 0.12–0.15), and **68–75% of those minority G4/5 votes come from Map1**, the reader who grades higher (Phase 0
and Phase 1). G4/5-majority patches are much cleaner: mean 1 − q is 0.04–0.07, and only 14–16% of their minority votes
come from Map1. So soft targets pull G3 patches toward G4/5 far more than the reverse, mostly carrying one reader's
grading bias. The shift is stronger with HSRL's frozen-backbone linear warm-up than with end-to-end supervised training.
This is supported by the vote counts. **It is tested directly in §8**: with Map1 excluded, the shift disappears.

### 6.4 Stage III and pseudo-labels with soft Stage II targets

| config | Stage III Δ acc | Stage III Δ split acc | τ = 0.85 coverage | precision | precision unanimous / split |
|---|---|---|---|---|---|
| HSRL hard, 30 ep | +0.020 | +0.008 (8/15 up) | 0.596 ± 0.196 | 0.923 | 0.958 / 0.796 |
| HSRL soft, 30 ep | +0.019 | **+0.014 (12/15 up)** | **0.459 ± 0.098** | **0.947** | 0.976 / 0.809 |
| HSRL hard, 60 ep | +0.011 | −0.001 (6/15) | 0.796 ± 0.043 | 0.902 | 0.942 / 0.796 |
| HSRL soft, 60 ep | +0.010 | +0.006 (8/15) | **0.511 ± 0.042** | **0.955** | 0.981 / 0.838 |

Soft Stage II targets make the classifier less confident, so at a fixed τ it accepts fewer pseudo-labels, and those it
accepts are more precise. §7 shows that this precision gain comes entirely from lower coverage. Stage III recovers part
of the split-vote loss, but final split-vote accuracy stays below the hard-target runs (§6.2).

### 6.5 Reading
1. **Peterson-style soft labels mainly improve calibration.** Brier −0.029 in 15 of 15 pairs at both budgets is the
   largest and most consistent effect in this study. Accuracy and AUROC improve slightly at 35 epochs (+0.006, +0.009).
   Balanced accuracy and split-vote accuracy do not improve. The best-calibrated model overall is supervised soft
   (Brier 0.142), better than any HSRL variant (≥ 0.156).
2. **Soft Stage II targets do not help HSRL.** Balanced accuracy drops by about 1 point at both schedules, consistent on
   all folds, because predictions shift toward G4/5 (§6.3). Accuracy is unchanged. Calibration improves after Stage II but
   mostly washes out after Stage III, which uses hard targets.
3. **Split-vote patches get worse, not better, with soft targets** (−0.7 to −2.3 points), in both supervised and HSRL.
   On this data, the information in vote fractions does not translate into better decisions on ambiguous patches.

---

## 7. Pseudo-label precision at equal coverage and coverage at equal precision (all runs, no retraining)

From each run's saved Stage III file: the Stage II model's confidence on every patch of the unlabelled pool (A5.4,
[pseudo_coverage/report.md](pseudo_coverage/report.md)). The pool is identical for every config within a fold, so
equal-coverage comparisons rank the same patches. Supervised-only runs have no Stage III and are not included.

![Precision vs coverage](REPORT_figures/precision_coverage.png)

### 7.1 Mean ± std over 15 runs per config

| config | precision @ 50% coverage | precision @ 80% coverage | coverage @ 93% precision | coverage @ 95% precision | split-vote share @ 50% coverage | actual τ = 0.85 point (coverage / precision) |
|---|---|---|---|---|---|---|
| HSRL original, 30 ep | 0.934 ± 0.031 | 0.868 ± 0.043 | 0.561 ± 0.150 | 0.457 ± 0.134 | 0.206 | 0.596 / 0.923 |
| without term 2, 30 ep | 0.956 ± 0.011 | 0.895 ± 0.019 | 0.647 ± 0.076 | 0.544 ± 0.069 | 0.200 | 0.795 / 0.897 |
| without Stage I | 0.882 ± 0.023 | 0.810 ± 0.023 | 0.300 ± 0.080 | 0.206 ± 0.074 | 0.226 | 0.290 / 0.932 |
| HSRL soft Stage II, 30 ep | 0.932 ± 0.033 | 0.865 ± 0.045 | 0.548 ± 0.155 | 0.453 ± 0.133 | 0.189 | 0.459 / 0.947 |
| HSRL original, 60 ep (dev.) | 0.957 ± 0.011 | 0.900 ± 0.021 | 0.678 ± 0.081 | 0.560 ± 0.072 | 0.207 | 0.796 / 0.902 |
| without term 2, 60 ep (dev.) | **0.961 ± 0.009** | **0.903 ± 0.014** | **0.681 ± 0.055** | **0.571 ± 0.052** | 0.204 | 0.815 / 0.899 |
| HSRL soft Stage II, 60 ep (dev.) | 0.956 ± 0.013 | 0.898 ± 0.018 | 0.662 ± 0.078 | 0.548 ± 0.082 | 0.177 | 0.511 / 0.955 |

The boundary c-rule (fold 0, 3 seeds) is within ±0.01 of HSRL original on fold 0 for every measure.

### 7.2 Paired differences (same fold and seed, 15 pairs)

| comparison | Δ precision @ 50% cov | Δ precision @ 80% cov | Δ coverage @ 93% prec | Δ split share @ 50% cov | consistent across folds? |
|---|---|---|---|---|---|
| without term 2 − HSRL, 30 ep | **+0.022 [0.010, 0.033]** | **+0.026 [0.012, 0.041]** | **+0.086 [0.042, 0.130]** | −0.006 | 3/3 folds (fold 1 largest: +0.048 / +0.18) |
| without Stage I − HSRL, 30 ep | **−0.052 [−0.060, −0.045]** | **−0.058** | **−0.262** | +0.020 | 3/3, 0/15 pairs higher |
| HSRL 60 ep − 30 ep | **+0.023 [0.010, 0.035]** | **+0.032 [0.019, 0.045]** (15/15) | **+0.117 [0.077, 0.157]** (15/15) | +0.001 | 3/3 |
| without term 2 − HSRL, 60 ep | +0.004 [0.000, 0.008] | +0.002 | +0.003 | −0.003 | 2/3 |
| HSRL soft − hard Stage II, 30 ep | −0.002 [−0.004, −0.000] | −0.003 | **−0.013 [−0.022, −0.004]** | **−0.017 [−0.026, −0.009]** (0/15 higher) | 3/3 |
| HSRL soft − hard Stage II, 60 ep | −0.001 | −0.002 | **−0.016 [−0.027, −0.005]** | **−0.030 [−0.039, −0.022]** (0/15 higher) | 3/3 |

### 7.3 Reading
1. **Comparisons at the fixed τ mislead**, as the supervisor's plan anticipated. At τ = 0.85, soft Stage II looks safer
   (precision 0.947 vs 0.923, 0.955 vs 0.902) but accepts much less of the pool (coverage 0.46 vs 0.60, 0.51 vs 0.80).
   At equal coverage its precision is the same or marginally lower. Likewise, without Stage I has the highest τ-point
   precision (0.932) only because it accepts 29% of the pool. At equal coverage it is the worst config by about 5 points.
2. **The genuine ranking improvements come from escaping the Stage I collapse.** Either removing term 2 (at 30 epochs)
   or training Stage I for 60 epochs raises precision at equal coverage by 2–3 points, and the coverage reachable at 93%
   precision by 9–12 points of the pool. Once both variants have escaped (60 vs 60), term 2 makes no difference. This
   matches §2 and §5.
3. **Soft targets change which patches are confident, not how many are right.** At equal coverage they accept fewer
   split-vote patches (−1.7 and −3.0 points of the accepted set), but overall precision does not improve.

---

## 8. Batch 4: does the soft-target shift toward G4/5 come from Map1? (test of §6.3)

All runs use the pre-built label set with Map1 excluded (`labels_benign-drop_excl-r1`), 5 seeds × 3 folds, in
`results/excl_r1/` (D28–D30):
- supervised hard and soft (Peterson), 35 epochs;
- HSRL with hard and with soft Stage II targets, Stage I 30 epochs. Each soft run reuses the Stage I of its hard pair (A5.3).

**Soft vs hard is compared only within this setting** (same fold and seed, 15 pairs). Against the with-Map1 runs only
the size of the soft − hard difference is compared, never raw metrics.

One run (`f0s3_hsrl`) crashed at 01:59 with a transient GPU-driver error (`CUDA error: unknown error` in the data
loader's pin-memory thread). Its paired soft run then failed for lack of a Stage I checkpoint. Both were redone from
scratch by the resumable queue. All 60 runs completed, so every comparison has 15 pairs.

### 8.1 What changes when Map1 is excluded

Excluding a reader changes which patches are kept, their majority labels and ties, the labelled subset, and the
val/test patches. Splits are redrawn by the same procedure on the same slide-grouped folds (A6.1).

| | with Map1 | Map1 excluded |
|---|---|---|
| kept patches (all folds) | 8,897 (G3 3,204 / G4/5 5,337 / tie 356) | 7,212 (G3 2,673 / G4/5 4,453 / tie 86) |
| unanimous patches | 68.6% | 81.6% |
| readers per kept patch | 3: 24%, 4: 51%, 5: 22%, 6: 3% | 3: 67%, 4: 28%, 5: 5% |
| labelled patches used, fold 0 / 1 / 2 | 488 / 470 / 509 | 415 / 386 / 420 |
| unlabelled pool, fold 0 / 1 / 2 | 4,548 / 4,409 / 4,781 | 3,786 / 3,511 / 3,834 |
| test patches, fold 0 / 1 / 2 | 3,004 / 3,186 / 2,707 | 2,305 / 2,664 / 2,243 |
| labelled G3 patches: mean q (share with any G4/5 vote) | 0.12–0.15 (43–56%) | 0.07–0.08 (24–26%) |
| labelled G4/5 patches: mean 1 − q (share with any G3 vote) | 0.04–0.07 (15–22%) | 0.03–0.06 (11–19%) |

Removing Map1 roughly halves the minority G4/5 votes on G3 patches, while the G4/5 side changes little. The soft targets
become much more symmetric.

### 8.2 Soft − hard, within each setting (paired, 15 pairs; 95% t-interval)

| comparison | metric | with Map1 | Map1 excluded |
|---|---|---|---|
| **HSRL, after Stage II** | predicted G4/5 rate | **+0.049 [+0.033, +0.065]** (15/15 pairs up) | −0.001 [−0.016, +0.015] (7/15) |
| | G3 recall | **−0.065 [−0.085, −0.045]** (0/15 up) | +0.001 [−0.020, +0.022] (8/15) |
| | G4/5 recall | **+0.040 [+0.026, +0.054]** | −0.001 [−0.013, +0.011] |
| | balanced accuracy | **−0.013 [−0.016, −0.009]** (0/15 up) | −0.000 [−0.006, +0.005] (8/15) |
| | Brier ↓ | **−0.010 [−0.017, −0.004]** | **−0.005 [−0.008, −0.002]** |
| | split-vote accuracy | **−0.023 [−0.033, −0.013]** (0/15 up) | −0.003 [−0.010, +0.005] |
| **HSRL, final (after Stage III)** | predicted G4/5 rate | **+0.039 [+0.020, +0.058]** | −0.008 [−0.026, +0.010] |
| | G3 recall | **−0.053 [−0.080, −0.026]** | +0.005 [−0.018, +0.027] |
| | balanced accuracy | **−0.011 [−0.019, −0.003]** | −0.003 [−0.007, +0.002] |
| | Brier ↓ | −0.002 [−0.005, +0.002] | +0.002 [−0.001, +0.005] |
| | split-vote accuracy | **−0.017 [−0.031, −0.003]** | −0.003 [−0.009, +0.003] |
| **Supervised, 35 ep (Peterson)** | predicted G4/5 rate | **+0.022 [+0.007, +0.037]** | −0.006 [−0.024, +0.012] |
| | G3 recall | −0.021 [−0.043, +0.000] | **+0.025 [+0.004, +0.046]** |
| | G4/5 recall | **+0.023 [+0.011, +0.034]** | +0.005 [−0.015, +0.024] |
| | balanced accuracy | +0.001 [−0.006, +0.007] | **+0.015 [+0.006, +0.023]** (14/15 up, 3/3 folds) |
| | Brier ↓ | **−0.029 [−0.032, −0.026]** | **−0.027 [−0.034, −0.020]** |
| | split-vote accuracy | −0.007 [−0.017, +0.002] | −0.002 [−0.012, +0.008] |

Bold = interval excludes 0. Per-run values, per-fold means and sign counts:
[excl_r1_summary/class_shift.md](excl_r1_summary/class_shift.md) and `class_shift_paired.csv`.

Raw values in the Map1-excluded setting, for completeness only. They are not comparable to the with-Map1 rows elsewhere
in this report:
- **Final bal acc:** supervised hard 0.762, soft 0.776; HSRL hard 0.767, soft 0.764.
- **Final Brier:** 0.179, 0.152, 0.160, 0.162 in the same order.
- **Stage I:** collapses in 15/15 HSRL runs and escapes in 6/15 by epoch 30.
- **Stage III pseudo-labels at τ:** coverage 0.55 (hard) vs 0.48 (soft), precision 0.923 vs 0.938.

### 8.3 Reading
1. **The shift toward G4/5 disappears when Map1 is excluded.** In HSRL after Stage II, the soft − hard change in
   predicted G4/5 rate goes from +0.049 to −0.001, and in G3 recall from −0.065 to +0.001. The balanced-accuracy cost
   (−0.013, 0/15 pairs better) and the split-vote cost (−0.023) also vanish. The same holds after Stage III.
2. **Soft targets still carry information without Map1, so the null shift isn't just an absence of soft signal.**
   Peterson-style training keeps almost all its calibration gain (Brier −0.027 vs −0.029). Without Map1 it now also
   improves balanced accuracy (+0.015, 14/15 pairs, all 3 folds) and G3 recall (+0.025). With Map1 it had neither.
3. **This supports the §6.3 explanation.** The shift was carried mainly by Map1's minority G4/5 votes on G3-majority
   patches. Two caveats:
   - Excluding Map1 also removes about half of all disagreement, and patches are left with fewer readers (3.4 vs 4.0
     per labelled patch). So the test cannot separate "Map1's bias" from "Map1 contributes most of the asymmetric
     disagreement".
   - Fold 0, the fold whose labelled set stays the most asymmetric without Map1, keeps a small residual shift
     (+0.029 predicted G4/5 after Stage II). That is consistent with the explanation, but it is one fold of three.
4. **For HSRL, soft Stage II targets are neutral without Map1** (bal acc −0.000, Brier −0.005). They no longer hurt,
   but they don't help either, unlike in end-to-end supervised training.

---

## 9. EXPLORATORY PILOT: interval losses on frozen ImageNet features (supervisor's plan, first test)

**This is an exploratory pilot, not part of the HSRL reproduction.** It tests the plan's question cheaply: do pairwise
reader relationships add anything beyond vote fractions? The design and success criterion were fixed before the main
run (D31–D35, A7.1–A7.6). One smoke run on fold 0, seed 0 was used only for timing; no setting changed afterwards.

Setup:
- **Features:** ImageNet EfficientNet-B2 features, cached once, so there is no HSRL training and no collapse.
- **Training:** on each fold's labelled patches only. A small head (1408 → 512 → 128) is trained per method.
- **Fixed tuples:** one fixed tuple set per (fold, seed), shared by every loss.
- **Evaluation:** a linear probe on hard majority targets, scored on test non-tie patches.
- **Interval losses:**
  - interval (feasibility) loss, plan §3;
  - independent worst-case loss, plan §4.
- **Vote modes, for both losses:**
  - linked: exact agreement among at least 3 shared pathologists, otherwise the counts bounds;
  - permuted: votes reassigned among each patch's readers;
  - counts_only: Fréchet bounds from q.
- **Same-feature baselines:**
  - linear probe, hard targets;
  - linear probe, soft targets;
  - head trained with HSRL terms 1 + 3;
  - annotator-aware classifier (one head per pathologist).

**Pre-registered success criterion:** at least +1 point on balanced or split-vote accuracy over the best baseline, in
at least 12 of 15 pairs and on at least 2 of 3 folds. "Linkage matters" = linked beats permuted by the same standard.

### 9.1 Results (15 fold–seed pairs)

| method | bal acc | split-vote acc | unanimous acc | Brier ↓ | retrieval ρ |
|---|---|---|---|---|---|
| Linear probe, hard | 0.702 ± 0.003 | **0.626** ± 0.013 | 0.729 | 0.267 | – |
| Linear probe, soft | 0.671 ± 0.014 | 0.586 ± 0.027 | 0.717 | 0.270 | – |
| Annotator-aware classifier | 0.720 ± 0.018 | 0.600 ± 0.026 | **0.807** | **0.188** | – |
| Head, HSRL terms 1 + 3 | 0.713 ± 0.017 | 0.600 ± 0.028 | 0.784 | 0.246 | 0.297 |
| Interval, linked | 0.724 ± 0.015 | 0.601 ± 0.017 | 0.802 | 0.241 | 0.306 |
| Interval, permuted | 0.724 ± 0.017 | 0.603 ± 0.023 | 0.801 | 0.242 | 0.313 |
| Interval, counts-only | 0.718 ± 0.020 | 0.593 ± 0.028 | 0.807 | 0.239 | 0.329 |
| Worst-case, linked | 0.725 ± 0.016 | 0.603 ± 0.018 | 0.801 | 0.239 | 0.315 |
| Worst-case, permuted | **0.726** ± 0.018 | 0.606 ± 0.023 | 0.801 | 0.240 | 0.321 |
| Worst-case, counts-only | 0.723 ± 0.015 | 0.605 ± 0.023 | 0.802 | 0.236 | **0.331** |

Retrieval ρ = Spearman correlation between embedding similarity and linked pathologist agreement on 20,000 held-out
test pairs (secondary).

**Pre-registered verdict: no method succeeds, and linkage does not matter.**
- **Against the best baseline for balanced accuracy** (the annotator-aware classifier): the interval losses gain only
  +0.003 to +0.006. At most 3 of 15 pairs reach +1 point, and no fold does.
- **Against the best baseline for split-vote accuracy** (the hard linear probe): every interval loss is 1.9–3.3 points
  worse.
- **Calibration:** every interval loss has a Brier score about 0.05 worse than the annotator-aware classifier.
- **Linked − permuted:** −0.001 balanced accuracy and −0.002 to −0.004 split-vote accuracy for both variants. Zero of
  15 pairs reach +1 point.

### 9.2 Robustness checks (secondary)
- **Five permutation draws:** linked − permuted stays between −0.002 and 0.000 balanced accuracy for every draw and for
  their mean. Never more than 1 of 15 pairs reaches +1 point.
- **Consistent reader renaming:** relabelling all pathologist IDs the same way changes the results by exactly 0.000 in
  all 15 pairs, as it must. This is a code sanity check.
- **Pilot with Map1 excluded** (its own label set and feature cache):
  - again no method succeeds and linkage does not matter (linked − permuted −0.002);
  - the best baseline is again the annotator-aware classifier (0.720);
  - the soft-label probe now equals the hard one (0.705 vs 0.707), whereas with Map1 it trailed by 3.1 points. This
    is a further cross-check of §8.

### 9.3 Reading
1. **Under the plan's own first test, linked reader decisions add nothing measurable beyond vote fractions** on this
   data. Linked and permuted votes give the same embeddings to within 0.2 points, with any number of permutation draws.
2. **The interval losses are competitive but not better.** They match the strongest same-feature baseline on balanced
   accuracy (+0.4 points, under the +1 point threshold). They lose on split-vote accuracy and on calibration.
3. **Counts-only bounds do as well as linked agreement**, and they give the best reader-agreement retrieval.
4. **Limits of the pilot:** frozen ImageNet features (balanced accuracy about 0.70–0.73, against about 0.78
   fine-tuned), one head architecture, fixed hyperparameters, and Gleason's readers varying per core. A null result here
   does not rule out an effect with fine-tuned features. By the plan's decision rule, though, the interval loss should not
   go into full HSRL on the strength of this pilot.

---

## 10. Reader-swap control: is the soft-label shift about Map1, or about removing a reader?

§8 left open whether the G4/5 shift is Map1's bias or simply the effect of removing a reader. We repeated the batch-4
design with **Map4** excluded instead (D37): soft vs hard targets, supervised (35 epochs) and HSRL (Stage I 30 epochs,
Stage I reused within each pair), 5 seeds × 3 folds. Map4 has similar coverage and no grading bias.

| | all pathologists | Map1 excluded | Map4 excluded |
|---|---|---|---|
| kept patches | 8,897 | 7,212 | 7,471 |
| mean readers per labelled patch | ~4.0 | 3.3–3.4 | 3.3–3.4 |
| labelled G3: mean q (share with any G4/5 vote) | 0.12–0.15 (43–56%) | 0.07–0.08 (24–26%) | 0.14 (44–46%) |
| **HSRL after Stage II, soft − hard: predicted G4/5 rate** | **+0.049** (15/15 pairs) | −0.001 | **+0.029** [+0.019, +0.038] (14/15) |
| … G3 recall | **−0.065** | +0.001 | **−0.040** [−0.053, −0.027] (0/15 up) |
| … balanced accuracy | **−0.013** | −0.000 | **−0.009** [−0.013, −0.005] |
| … split-vote accuracy | **−0.023** | −0.003 | **−0.012** [−0.016, −0.008] |
| Supervised, soft − hard: predicted G4/5 rate | **+0.022** | −0.006 | **+0.020** |
| … balanced accuracy | +0.001 | **+0.015** | +0.006 (not significant) |
| … Brier | **−0.029** | **−0.027** | **−0.028** |

Each column is a within-setting paired difference (15 pairs). Raw metrics are not compared across settings.

**Reading.**
- **The reader count is not the explanation.** Excluding Map4 leaves the same number of readers per patch as excluding
  Map1, yet the soft-label shift toward G4/5 remains: about 60% of its full-panel size, all folds, 14 of 15 pairs.
- **What differs is Map1's votes.** Excluding Map4 leaves the minority G4/5 votes on G3 patches unchanged; excluding Map1
  halves them. So the shift is carried by Map1's minority votes specifically, which is what "Map1's grading bias" means
  here.
- **The shift tracks how one-sided the minority votes are.** Compare the mean minority-vote share of labelled G3
  patches with that of G4/5 patches:
  - all pathologists: G3 patches carry 2.3–3.2× more;
  - Map4 excluded: still 2.1–3.2× more;
  - Map1 excluded: only 1.4–2.3× more.
- **The calibration gain from soft labels is the same in all three settings** (Brier −0.027 to −0.029).

This resolves the caveat in §8.3 point 3.

---

## 11. Tile-size sensitivity: 1024 px tiles (D9, D38)

The 4 main configurations, re-run on 1024 px tiles resized to 224 px. Everything else is as in §1–§3. This is a
different, smaller dataset: 2,090 patches, about 120 labelled per fold, and each tile covers 4× the tissue. Only
within-setting comparisons are meaningful.

| config (1024 px) | acc | bal acc | AUROC | Brier ↓ | acc split-vote | pseudo-label coverage / precision |
|---|---|---|---|---|---|---|
| Supervised baseline | 0.824 ± 0.010 | 0.811 ± 0.013 | 0.894 | 0.140 | 0.676 | – |
| HSRL | 0.824 ± 0.015 | 0.810 ± 0.020 | 0.897 | **0.133** | 0.672 | 0.60 / 0.944 |
| HSRL without term 2 | 0.821 ± 0.016 | 0.806 ± 0.026 | 0.895 | 0.136 | 0.666 | 0.63 / 0.939 |
| HSRL without Stage I | 0.663 ± 0.033 | 0.696 ± 0.026 | 0.780 | 0.218 | 0.657 | **0.09** / 0.987 |

Paired over 15 pairs:
- **HSRL − supervised:** bal acc −0.001 [−0.012, 0.010], Brier −0.007 [−0.012, −0.001] (better on all 3 folds).
- **HSRL − without term 2:** +0.004 [−0.013, 0.022].
- **HSRL − without Stage I:** +0.115 (15/15 pairs).

**Reading.**
- **Stage I does not collapse on 1024 px tiles.** In 0 of 15 HSRL runs does the spread fall below 0.1·s0; the minimum
  spread is 0.24 ± 0.08 and the final spread 1.69, and the hinge terms switch off as training proceeds.
- **Term 2 makes no difference here** (+0.4 points, folds disagree). This fits §2: its main effect at 512 px was the
  delayed escape.
- **HSRL is still only level with supervised training** (−0.1 points), with the same small calibration advantage.
  **So the collapse is not the whole reason HSRL fails to beat supervised training.** Even when Stage I works as
  intended, end-to-end supervised fine-tuning on the same labels reaches the same accuracy.
- **Why no collapse here is untested.** One candidate: with about 120 labelled patches, Stage I takes about 4× fewer
  optimisation steps.
- **Without Stage I:** the frozen-feature linear classifier is weak with so few labels. It accepts only 9% of the pool
  as pseudo-labels (as little as 1% in one run), so its Stage III barely trains. This is flagged, not tuned.

---

## 12. MHIST: reproduction of the paper's Table 2 and Table 4 (D39, A8)

MHIST is the paper's own benchmark: HP vs SSA, 224 px images, official split of 2,175 train and 977 test images.
Votes are released as counts only (q = SSA votes / 7), so this section uses no reader identities.
- "Fold" k here is a labelled draw k with seed k (A8.2): 10% of train (218 images, 63 SSA) labelled, 10% held out for
  validation, the rest unlabelled.
- The test set is the same 977 images for every draw. So mean ± std and the paired intervals are over 5 draws. The
  aggregator's "held-out slides" wording does not apply here.
- All settings are as on Gleason (paper settings, A8.3). Source: `results/mhist_summary/`.

**Table 2 / Table 4 side by side** (%, mean ± std over 5 draws; macro recall = balanced accuracy).

| method | labels | acc (ours) | macro P | macro R | macro F1 (ours) | paper acc | paper F1 |
|---|---|---|---|---|---|---|---|
| Supervised | 100% | 84.5 ± 1.6 | 83.9 | 82.4 | 83.0 ± 1.8 | 86.0 ± 0.4 | 84.1 ± 0.6 |
| Supervised (not in the paper) | 10% | 76.7 ± 2.8 | 75.5 | 74.9 | 74.9 ± 2.7 | – | – |
| FixMatch, DASH, FlexMatch, Path-CLIP (paper only) | 10% | – | – | – | – | 70.2 – 74.8 | 68.9 – 74.8 |
| HSRL | 10% | 77.6 ± 2.2 | 76.5 | 75.2 | 75.4 ± 2.5 | 86.18 ± 0.94 | 83.98 ± 1.10 |
| HSRL without Stage I | 10% | 73.7 ± 1.4 | 72.2 | 70.1 | 70.6 ± 2.1 | 81.17 | 75.65 |
| HSRL, triplet only | 10% | 78.3 ± 2.0 | 77.8 | 75.0 | 75.7 ± 2.1 | 83.42 | 80.48 |
| HSRL without term 2 (ours) | 10% | 78.6 ± 1.0 | 77.5 | 76.5 | 76.6 ± 1.7 | – | – |

**Paired differences over the 5 draws** (accuracy, points, 95% interval):

| comparison | ours | paper |
|---|---|---|
| HSRL − supervised (10%) | +0.8 [−0.5, +2.1], 3/5 draws | not reported |
| HSRL − without Stage I | +3.8 [+2.6, +5.1], 5/5 | +5.0 |
| HSRL − triplet only | −0.7 [−2.6, +1.1], 2/5 | +2.8 |
| HSRL − without term 2 | −1.0 [−4.3, +2.2], 3/5 | – |
| Supervised 100% − HSRL | +6.9 [+3.1, +10.7], 5/5 | −0.2 |

HSRL − supervised (10%), other metrics:
- AUROC: +1.3 [−0.2, +2.7], better in 5/5 draws.
- Brier: −0.018 [−0.028, −0.009], better in 5/5.

**Reading.**
- **The full-label pipeline reproduces.** Supervised training on 100% of the labels reaches 84.5 / 83.0 F1, against the
  paper's 86.0 / 84.1. So data loading, evaluation and the backbone are not where the gap comes from.
- **HSRL at 10% does not reproduce.** We get 77.6 / 75.4 F1, against the paper's 86.18 / 83.98: about 8.6 points lower.
  The gap is similar for every HSRL variant, including "without Stage I" (−7.4). That variant has almost no HSRL-specific
  code: a linear classifier on frozen ImageNet features, then pseudo-label fine-tuning.
- **Same picture as on Gleason.** HSRL is level with supervised training on the same 10% (+0.8 accuracy, interval
  includes zero), with consistently better calibration and ranking (Brier and AUROC better in 5/5 draws).
- **Plain supervised training on 10% (76.7) already beats all four of the paper's other 10% methods** (FixMatch 70.5,
  DASH 70.2, FlexMatch 73.1, Path-CLIP 74.8). The paper's tables have no supervised-10% row.
- **Ablations.** Removing Stage I hurts, as in the paper (+3.8 for full HSRL, 5/5). The paper's gain of full HSRL over
  the triplet-only version (+2.8) does not appear (−0.7). Dropping term 2 is again the best HSRL variant, though within
  noise, as on Gleason (§4, §11).
- **Stage I collapse is milder than at 512 px on Gleason.** All 15 Stage I runs shrink early: the minimum spread is
  8–22% of its starting value, reached at epochs 6–19. Two runs cross the collapse threshold (HSRL and triplet-only on
  draw 3). Both escape by epochs 29 and 26. Final kNN balanced accuracy is 0.76.
- **Stage III adds about 1 point** (accuracy +1.0, 4/5 draws). It accepts 70% of the pool at τ = 0.85, with 91% precision
  against the hidden majority labels (unanimous 98%, split-vote 87%). Without Stage I it accepts only 36% and loses
  2.1 points.
- **What this does and does not show.** The 8-point gap at 10% labels cannot be traced from the paper alone. It may be
  something missing from our HSRL implementation, or a difference in an unreported part of the paper's 10% protocol. That
  could be how the labelled 10% is drawn, how the model is selected, or the training length. The full-label match rules
  out our data and evaluation code. The near-identical gap for the variant without Stage I points away from the
  structural loss itself.

### 12.2 Label curve for supervised training (A8.6)

Supervised training (35 epochs) on 10 / 20 / 50 / 100% of the training labels. Test accuracy and macro F1 in %, mean ±
std over 5 draws:

| labelled | images | acc | macro F1 | bal acc | Brier ↓ | acc split-vote |
|---|---|---|---|---|---|---|
| 10% | 218 | 76.7 ± 2.8 | 74.9 ± 2.7 | 74.9 | 0.187 | 71.9 |
| 20% | 435 | 80.1 ± 1.1 | 78.8 ± 1.1 | 79.2 | 0.163 | 74.9 |
| 50% | 1,088 | 83.6 ± 1.5 | 82.1 ± 1.8 | 81.5 | 0.133 | 79.3 |
| 100% | 1,957 | 84.5 ± 1.6 | 83.0 ± 1.8 | 82.4 | 0.125 | 80.7 |

- Each step up in labels helps in 5/5 draws (vs 10%: +3.3 at 20%, +6.9 at 50%).
- **Plain supervised training never reaches the paper's 86.18% for HSRL at 10%, even with all labels.** In our hands
  the paper's 10% result would mean HSRL turns 218 labels into more than full supervision gives.
- Doubling the labels (10% → 20%) gives +3.3 points, about 4× the gain HSRL gives over supervised at 10% (+0.8).

### 12.3 Soft labels on MHIST (A8.7)

Targets (1 − q, q) with q = SSA votes / 7, labelled images only.

| comparison | acc | bal acc | Brier | acc split-vote |
|---|---|---|---|---|
| supervised soft − supervised | +1.3 [−1.9, +4.5], 3/5 | +1.7 [−0.8, +4.1], 4/5 | **−0.034 [−0.057, −0.010], 5/5** | +1.0, 3/5 |
| HSRL soft − HSRL | −0.6 [−1.8, +0.7], 1/5 | +1.9 [−0.1, +3.9], 5/5 | −0.004, 4/5 | **−1.6 [−2.6, −0.6], 0/5** |
| HSRL soft − supervised soft | −1.0, 3/5 | +0.6, 3/5 | +0.011, 2/5 | −1.7, 2/5 |

- **Soft targets in supervised training give the best-calibrated 10% model** (Brier 0.153 against 0.187, better in
  5/5 draws). Accuracy gains are within noise. This matches Gleason (§6).
- **In HSRL, soft Stage II targets shift predictions toward SSA again.** The final predicted SSA rate is 43.4%
  against 34.5% with hard targets; the true test rate is 36.8%. That raises balanced accuracy (+1.9) but costs
  split-vote accuracy in every draw (−1.6). On Gleason the same kind of shift went toward G4/5 and was traced to Map1
  (§8). MHIST has no reader identities, so a single reader cannot be checked here.
- The soft Stage II head is less confident. At τ = 0.85 it accepts only 30% of the pool (hard: 70%), so Stage III
  trains on far fewer pseudo-labels. Before Stage III the predicted SSA rate is the same for both (36.5%), so the shift
  arises in Stage III. Its exact cause is untested.

### 12.4 Counts-only tuple census (A8.8)

On MHIST the same 7 pathologists read every image, so the vote-count bounds on pairwise agreement are exact.
"Certified" = the ordering HSRL imposes holds for any assignment of votes to readers; "contradicted" = it fails for any
assignment. Mean over 5 draws, % of tuples:

| term | ordering | random tuples: certified / contradicted / undecided | mined tuples (Stage I, epoch 0 → 29): certified / contradicted / undecided |
|---|---|---|---|
| 1 | s_ap > s_an | 84 / 0 / 16 | 81 / 0 / 19 → 79 / 0 / 21 |
| 2 | s_ap > s_nc | 20 / 18 / 62 | 16 / 17 / 68 → 18 / 13 / 70 |
| 3 | s_ap > s_ac | 84 / 0 / 16 | 81 / 0 / 19 → 78 / 0 / 22 |

- **Terms 1 and 3 are never contradicted by the votes, and about 80% are proven.**
- **Term 2 is proven in only 16–20% of tuples and disproven in 13–18%.** The votes leave the rest undecided. This
  repeats the Gleason census (§4: term 2 unsupported in about 63% of tuples), now with an exact test on a second
  dataset.
- **Pseudo-label errors.** Accepted pseudo-labels are wrong on 2.2% of unanimous images and 13.3% of split-vote images.
  Wrong ones lie closer to labelled images whose tuples are undecided: AUROC 0.64 ± 0.05 overall, 0.62 within split-vote
  images. This is a modest signal, not a strong predictor. The core-level analysis does not apply (no cores).

### 12.5 Pseudo-label precision at equal coverage

Same pool for every configuration within a draw (`results/mhist_pseudo_coverage/`).

| config | precision at 50% coverage | precision at 70% coverage | coverage at 95% precision |
|---|---|---|---|
| HSRL | 0.956 | 0.911 | 0.53 |
| without term 2 | 0.956 | 0.913 | 0.54 |
| triplet only | 0.951 | 0.915 | 0.52 |
| soft Stage II | 0.954 | 0.913 | 0.53 |
| without Stage I | 0.904 | 0.863 | 0.25 |

- **Only Stage I matters for pseudo-label quality.** Without it, precision at equal coverage drops by about 5 points
  (5/5 draws). Every other variant ranks the pool equally well (differences ≤ 0.5 points, signs mixed).
- Soft targets look more precise at τ = 0.85 (0.977) only because they accept less of the pool (30%), the same
  artefact as on Gleason (§7).

### 12.6 Protocol checks for the 10% gap (D41)

Three guesses at how the paper's 10% protocol could differ from ours, each tested on the same 5 draws
(`results/mhist_protocol/`, summaries in `results/mhist_protocol_summary/`). Accuracy in %, mean over 5 draws.

| check | supervised | HSRL | HSRL − supervised |
|---|---|---|---|
| our protocol (§12.1) | 76.7 | 77.6 | +0.8 |
| (a) model chosen at the best **test** epoch (invalid, upper bound) | 78.3 | 78.1 | – |
| (b) 10% of **all** images labelled (315 instead of 218) | 79.1 | 80.1 | +1.0 (4/5) |
| (c) images resized to 288 px (B2's native size) | 77.7 | 79.1 | +1.4 (4/5) |
| paper | – | 86.2 | – |

- **(a) Picking the epoch on the test set** inflates accuracy by only 1.6 points (supervised) and 0.5 points (HSRL).
  Picking it on the validation set changes almost nothing (+0.5 supervised, −0.8 HSRL). The logging runs reproduce the
  normal runs exactly, so logging did not change training.
- **(b) Labelling 10% of all images** adds 2.3–2.6 points (5/5 draws), as the label curve (§12.2) predicts for about
  100 extra labels.
- **(c) 288 px input** adds 0.9 (supervised, 4/5) and 1.5 points (HSRL, 4/5; split-vote accuracy +1.7, 5/5).
- **Reading.** Each check moves the numbers in the paper's direction, but by 0.5–2.6 points. Even all three added
  together would leave HSRL at about 82%, still about 4 points short of 86.2%. None of the three explains the gap. Under
  every protocol, HSRL stays within about 1 point of supervised training on the same labels (CIs include 0), with better
  Brier in 4/5 draws.

### 12.7 EXPLORATORY PILOT on MHIST: counts-only interval losses on frozen features (D40)

Same pilot as §9 (cached ImageNet EfficientNet-B2 features, small head, linear probe on hard targets), on MHIST's 5
labelled draws × 3 seeds = 15 pairs. MHIST has no reader identities, so only the counts-only bounds are possible, and
there is no linked/permuted test. On MHIST these bounds are exact (the same 7 readers read every image). Votes enter only
for the 218 labelled training images. The criterion was fixed in advance: at least +1 point on balanced or split-vote
accuracy over the best baseline in at least 12/15 pairs and in at least 4/5 draws.

| method | bal acc | split-vote acc | unanimous acc | Brier ↓ |
|---|---|---|---|---|
| Linear probe, hard | 0.721 ± 0.026 | 0.650 ± 0.029 | 0.794 | 0.274 |
| Linear probe, soft | 0.695 ± 0.023 | 0.638 ± 0.026 | 0.784 | 0.252 |
| Head, HSRL terms 1 + 3 | 0.707 ± 0.039 | 0.696 ± 0.031 | 0.795 | 0.246 |
| **Interval, counts-only** | **0.743** ± 0.021 | **0.720** ± 0.021 | 0.834 | 0.218 |
| Worst-case, counts-only | 0.742 ± 0.025 | 0.712 ± 0.021 | **0.841** | 0.221 |

**Pre-registered verdict: the interval loss succeeds on MHIST.**
- Interval vs the hard probe (best on balanced accuracy): **+2.2 points** (CI +1.4 to +3.0), ≥ +1 point in 12/15
  pairs and 4/5 draws.
- Interval vs the HSRL-terms head (best on split-vote accuracy): **+2.4 points** (CI +1.5 to +3.4), 13/15 pairs, 4/5
  draws.
- Brier is better than the hard probe in 15/15 pairs (−0.056).
- The worst-case variant passes on balanced accuracy only (split-vote: 8/15 pairs).
- Draw 4 is the exception for balanced accuracy (−0.2 points).

**Reading, with limits.**
1. This is the first positive result for the plan's interval loss. It comes on the dataset where counts-only bounds are
   **exact**. On Gleason, where readers vary per core and the counts bounds are loose, the same pilot was null (§9).
   That contrast is a hypothesis for why, not a test of it.
2. The gain does not come from soft targets as such: the soft probe is **worse** than the hard probe (−2.6 balanced
   accuracy). It comes from using the votes as pairwise constraints.
3. Limits: frozen ImageNet features, one head, fixed hyperparameters, 218 labelled images, and no test of linkage
   (MHIST has no reader IDs). With frozen features the interval head reaches 75.8% accuracy, close to fine-tuned
   supervised training (76.7%), but these are different setups and not a paired comparison.
4. By the plan's decision rule, this result is what would justify moving the interval loss into full HSRL on MHIST.
   That step needs the user's go-ahead and has not been run.

### 12.8 Line-by-line check of our method against the paper (§3–4.7)

**Everything the paper specifies, we match.**
- Model: EfficientNet-B2 (ImageNet), a two-layer MLP head to a 128-d L2-normalised embedding, squared Euclidean
  distance, Eq. 5 with α = 1.0, β = 0.5, γ = 0.5, and the classifier on backbone features (Eq. 2).
- Stage I: AdamW, lr 1e-4, wd 1e-4, 30 epochs, labelled data only, no CE.
- Stage II: backbone and head frozen, CE, 5 epochs, lr 1e-3.
- Stage III: one pseudo-labelling pass, τ = 0.85, labelled + accepted pseudo-labelled data, CE, all parameters,
  10 epochs, lr 1e-5.
- Data: 224 px input, H/V flips, colour jitter.
- Metrics: accuracy and macro P/R/F1.
- Parameter counts match Table 3 exactly: 7.70M for the backbone, 9.87M with the head (paper: 7.7M / 9.9M).

**One deliberate difference:** random 90° rotations instead of the paper's 180° rotation (user decision D13). It is
unlikely to matter by much: flips plus 180° already give 4 of the 8 orientations.

**Not specified by the paper (our choices, A2.x and A8.x):**
- how n and c are chosen (we use the nearest and second-nearest other-class samples in a balanced batch of 32);
- batch size and sampler;
- jitter strengths;
- the optimiser in Stages II and III;
- BatchNorm handling;
- model selection (we use the last epoch);
- the supervised baseline's schedule;
- for MHIST, which images form the 10% and **which test set is used**. The paper says "official test set" for PCam
  but not for MHIST.

**What the paper's own ablation tells us.** The paper's "w/o Stage I" uses none of the HSRL-specific choices above.
It is a classifier on frozen ImageNet features, then 10 epochs of self-training at lr 1e-5. The paper reports 81.17%
for it; we get 73.7%. That gap (7.5 points) is about as large as the full-HSRL gap (8.6 points). So the tuple mining and
the other Stage I choices cannot be the main cause. The gap must sit in something shared by every 10% run: the data
protocol, or the unstated Stage II/III details. By our label curve (§12.2), 81% is what plain supervised training
reaches with about 20–30% of the labels, and a pipeline that fine-tunes the backbone only at lr 1e-5 should do worse
than that, not better.

**Stage II convergence (checked 2026-11-07 from the §12.1 run files, no new runs).** The paper says Stage III starts
"after the classifier has converged". Our Stage II follows the paper's schedule: 5 epochs at lr 1e-3. With 218
labelled images and batch size 32 (our choice), that is about 35 steps.
- With Stage I features, training accuracy reaches 0.95–1.0 by epoch 2.
- On plain ImageNet features (w/o Stage I), it is still rising at epoch 5: 0.58–0.69 → 0.76–0.87 in every draw.
- Test accuracy after Stage II is almost the same either way: 75.9 w/o Stage I, 76.6 HSRL, 77.2 triplet-only.
- Stage III then moves them apart. It costs w/o Stage I 2.2 points (accepting 36% of the pool) and adds about 1 point
  to the others.
- So part of our Stage I gain (+3.8) may come from an under-trained classifier in the ablation, not from Stage I itself.
- This does not explain the HSRL gap, because HSRL's own Stage II converges. Batch size, and so the number of Stage II
  steps, is not given in the paper.

**The test set matters by about 4 points.** Our validation set is a random 10% of the official train partition. On it,
every model scores 3–4 points higher than on the official test set:

| config | val acc (random 10% of train) | official test acc | val − test (5 draws) |
|---|---|---|---|
| supervised 10% | 80.6 | 76.7 | +3.8 |
| supervised 20% | 83.0 | 80.1 | +2.9 |
| supervised 100% | 88.1 | 84.5 | +3.6 |
| HSRL 10% | 81.9 | 77.6 | +4.4 |

The official test set has more SSA (36.8%, against 29.0% in train), and MHIST releases no patient or slide IDs.
**Reading:** if the paper evaluated MHIST on a random split rather than the official test set, that alone could account
for about 4 of the 8.6 points. Adding the other protocol effects in §12.6 (labelling 10% of all images +2.6, 288 px
+1.5, epoch choice +0.5) would bring HSRL close to 86%. These effects are not necessarily additive, and the
validation sets are small (218 images), so this is a plausible account, not a demonstrated one. Only the authors'
split can settle it. §12.10 tests the random-split part directly.

### 12.9 EXPLORATORY PILOT on fine-tuned features: does the §12.7 gain survive? (D42)

The §12.7 pilot repeated with only the features changed. Draw k uses the backbone of its own supervised 10% run
(`results/mhist/f{k}s{k}_supervised`, trained on the same 218 labelled images). A guard refuses any other checkpoint.
Methods, head, probe, tuples, seeds and the criterion are unchanged (D40). Results in `results/pilot_ft_mhist/`.

| method | bal acc | split-vote acc | unanimous acc | Brier ↓ | bal acc on frozen ImageNet features (§12.7) |
|---|---|---|---|---|---|
| Linear probe, hard | 0.756 ± 0.033 | 0.670 ± 0.038 | 0.861 | 0.261 | 0.721 |
| Linear probe, soft | 0.703 ± 0.022 | 0.634 ± 0.030 | 0.820 | 0.233 | 0.695 |
| Head, HSRL terms 1 + 3 | 0.760 ± 0.032 | 0.686 ± 0.040 | 0.865 | 0.248 | 0.707 |
| Interval, counts-only | 0.759 ± 0.029 | 0.691 ± 0.036 | 0.868 | 0.226 | 0.743 |
| Worst-case, counts-only | **0.765** ± 0.025 | **0.701** ± 0.033 | **0.878** | **0.220** | 0.742 |

Sanity anchor (fixed in advance): the hard probe reaches 75.6% balanced accuracy, close to the supervised model's own
74.9% (76.7% accuracy) on the same test set. The features are what we meant them to be.

**Pre-registered verdict: neither interval loss passes on fine-tuned features.**
- The best baseline is now the HSRL-terms head on both metrics.
- Interval vs that head: balanced accuracy **−0.1 points** (CI −0.6 to +0.5), ≥ +1 point in 1/15 pairs and 0/5 draws.
  Split-vote accuracy **+0.5** (CI 0.0 to +1.0), 3/15 pairs, 1/5 draws.
- Worst-case vs that head: split-vote accuracy **+1.5** (CI +0.9 to +2.1), ≥ +1 point in 11/15 pairs and 4/5 draws.
  This is one pair short of the 12/15 threshold, so it fails. Balanced accuracy +0.5, 6/15 pairs.
- Calibration survives: Brier is better than the head in 15/15 pairs for both losses (−0.021 and −0.028). This is
  smaller than on frozen features (−0.056).

**Reading (fixed beforehand in D42): the §12.7 accuracy gain is specific to frozen ImageNet features.**
- The interval head itself barely moved between feature sets (74.3 → 75.9 balanced accuracy).
- The baselines caught up: the HSRL-terms head gained 5.3 points and the hard probe 3.5.
- The likeliest account: on weak features, the vote constraints supplied information the features lacked. Once the
  backbone has been fit to the labels, that information is mostly already in the features.
- What remains is a consistent calibration gain and a borderline split-vote gain for the worst-case variant.

Limit: this tests the losses on a fixed backbone that has already seen the same 218 labelled images. It does not test
them inside end-to-end training, where they would shape the features. That would be the full-HSRL test, which still
needs the user's go-ahead.

### 12.10 Random-split check for the 10% gap (D43)

For each draw, the test set is 977 images (the official test size) drawn at random from all 3,152 images, stratified by
label (31.4% SSA). Validation and labelled sets are then drawn from the rest exactly as before. There are 5 draws, one
seed each, with Batch 6 settings otherwise. Results in `results/mhist_randsplit/`.

The test sets differ from the official one and from each other, so the comparison is of means, not paired runs. MHIST
has no patient IDs, so images of one polyp can land on both sides. The generated summary's header says "held-out slides"
and "3 folds". That wording comes from the Gleason template: here there are 5 draws, each with a random test set.

| config | official test acc (§12) | random-split acc | change | paper |
|---|---|---|---|---|
| supervised 10% | 76.7 | 81.6 ± 2.5 | +4.8 | — |
| HSRL 10% | 77.6 | 82.2 ± 1.6 | +4.6 | 86.18 |
| HSRL w/o Stage I 10% | 73.7 | 75.2 ± 1.4 | +1.4 | 81.17 |
| supervised 100% | 84.5 | **88.3** ± 0.8 | +3.8 | 86.0 |

Changes are computed before rounding.
- Balanced accuracy rises by about the same amount: +4.3, +3.6, +1.2 and +3.5. So the rise is not just the different
  class mix.
- Macro F1: HSRL 79.1 (paper 83.98), supervised 100% 86.3 (paper 84.1).

Paired within the random split (same draw):
- HSRL − supervised 10%: **+0.6 accuracy** (CI −1.0 to +2.1), better in 2/5 draws. Balanced accuracy −0.3.
- Supervised 100% − HSRL: **+6.1** (CI +4.0 to +8.3), 5/5 draws.
- HSRL − w/o Stage I: +7.0, 5/5 draws (paper: +5.0).
- As on the official split, Stage I crosses the collapse threshold in 2/5 runs and both escape.

**Reading (fixed beforehand in D43): a random split explains part of the absolute gap, not the paper's HSRL advantage.**
1. The predicted rise appears. Three of the four configurations gain 3.8–4.8 points, about half of the 8.6-point gap
   for HSRL.
2. The paper's pattern does not appear. Supervised 100% overshoots the paper (88.3 vs 86.0), while HSRL 10% stays 4
   points below it (82.2 vs 86.18) and level with supervised 10%. HSRL is 6.1 points behind full supervision here; in
   the paper it is 0.2 points ahead.
3. No single protocol we tried reproduces all of the paper's numbers. The paper's supervised 100% (86.0) sits between
   our official-split (84.5) and random-split (88.3) results. Its HSRL 10% (86.18) would need a 10% method to match full
   supervision, which we see under neither protocol.
4. The "w/o Stage I" ablation barely moves (+1.4) and stays 6 points below the paper's 81.17. The account in §12.8 (the
   gap sits in something shared by every 10% run) holds only in part: the split is shared, but it lifts this
   configuration much less than the others.

### 12.11 Extension plan step 1: does the joint four-image loss differ from the pairwise worst case? (D44)

No training. The plan's joint loss (§4) takes the worst reader allocation that is consistent with all four images'
votes at once. Its matched baseline takes each pair's worst case on its own. They differ only when the six pairwise
worst cases cannot hold together. `analysis/joint_check.py` measured how often that happens.
- Inputs: real tuples (those HSRL mined in the last Stage I epoch, plus 1,000 random ones per run) and real embeddings
  (end of Stage I of every HSRL run: 5 MHIST draws, 15 Gleason runs).
- Votes of labelled training images only.
- Allocation models: MHIST exact (7 readers, integer, MILP) and the LP relaxation; Gleason relaxation only.
- Results in `results/joint_check/`.

| dataset | tuples | model | tuples with a gap | mean gap where there is one (share of loss) | all pairwise worst cases jointly possible (embedding-free) |
|---|---|---|---|---|---|
| MHIST | mined | exact | **21.9% ± 7.2** | **8.1%** | 36.5% of tuples |
| MHIST | random | exact | 13.0% ± 3.7 | 8.0% | 42.8% |
| Gleason | mined | relaxation | 11.1% ± 8.2 | 8.6% | 86.1% |
| Gleason | random | relaxation | 7.7% ± 5.6 | 8.6% | 89.5% |

- **Pre-registered reading (D44): met.** On MHIST mined tuples, 21.9% have a gap (bar: 10%). The gaps average 8.1% of
  the loss (bar: 5%). Per draw the share ranges from 12.9% to 33.5%.
- **Where gaps come from.** A gap needs at least three split-vote images in the tuple. With two or fewer, only one
  pair agreement is free, so the joint and pairwise worst cases coincide (0 gaps in about 22,700 such tuples). MHIST
  mined tuples with three split-vote images have a gap 17% of the time, and with four, 59%.
- **Exact vs relaxation.** On MHIST the LP relaxation gave exactly the exact integer value on every tuple, so the
  relaxation costs nothing here.
- **Gleason** (common-panel model) is smaller and depends strongly on the fold: fold means 11.4%, 20.4% and 1.5%.
- **Gradient.** Where there is a gap, the joint gradient differs from the pairwise one (cosine 0.92 on MHIST).
- **Explicit case** (plan §6 asks for one), MHIST draw 2: q = (4/7, 4/7, 3/7, 3/7). The pairwise worst cases put all
  four cross-class pairs at agreement 6/7 while the two same-class pairs sit at 1/7, which no allocation of 7 readers
  allows. The joint worst case is 0.526 against 0.707 (−26%).
- Caveat: these are embeddings trained with majority-label tuples; a network trained with the joint loss would end
  elsewhere. This measures the starting situation, not the trained one.

### 12.12 Extension plan step 2: annotation-aware Stage I losses inside full HSRL (D45)

Only Stage I's structural loss changes. Mining, schedule, Stage II (soft targets) and Stage III stay as in the matched
baseline `hsrl_soft`, and nothing was tuned. Votes of labelled training images only. Runs in `results/mhist_ext/` and
`results/gleason_ext/`. Summaries in `results/mhist_ext_summary/`, `results/mhist_ext_pseudo_coverage/`,
`results/gleason_ext_summary/` and `results/gleason_ext_pseudo_coverage/`.

**MHIST** (5 draws, counts-only votes, which are exact here). Final test metrics; Δ is paired with `hsrl_soft` on the same draw.

| Stage I loss | bal acc | Δ bal acc (pts) | draws > 0 | Δ split-vote acc | Δ Brier | collapsed |
|---|---|---|---|---|---|---|
| HSRL (`hsrl_soft`, baseline) | 77.1 ± 2.8 | – | – | – | – | 1/5 |
| supported ordering (certified hinges only) | 77.6 ± 2.2 | +0.5 | 3/5 | +1.3 | −0.6 | 0/5 |
| control: same number, random | 77.0 ± 2.3 | −0.2 | 2/5 | +0.3 | −0.6 | 1/5 |
| control: same number, most extreme votes | 78.7 ± 1.4 | +1.5 | 3/5 | +2.3 (5/5) | −0.9 | 0/5 |
| interval (6 pairs) | 78.0 ± 1.2 | +0.9 | 2/5 | +1.8 | −1.0 | 0/5 |
| independent worst case (6 pairs) | 77.5 ± 2.0 | +0.4 | 4/5 | +1.8 | −0.9 | 0/5 |
| joint four-image worst case (exact) | 77.3 ± 2.1 | +0.1 | 3/5 | +1.0 | −0.2 | 0/5 |

Supervised 10% with soft labels: 76.5 ± 2.7.

- **Pre-registered reading (D45): no loss passes.**
  - Criterion 1 (≥ +1.0 mean and ≥ 4/5 draws): the only mean gain above +1.0 is the confidence control, at 3/5 draws.
    The only 4/5 is the worst case, at +0.4.
  - Criterion 2: the certificate does not beat its controls. Supported − random is +0.7 (4/5), and supported −
    confidence is −1.1 (1/5). Keeping the hinges whose images have the most one-sided votes works at least as well as
    keeping the hinges the votes provably support.
  - Criterion 3: joint − worst case is −0.2 (2/5). Step 1 found that the two differ on 22% of mined tuples, but that
    difference does not change what the network learns.
- **Where the gains come from.** Every loss, including the random control, gains in draws 2 and 3 (+0.2 to +4.3).
  These are HSRL's two weakest draws (75.7 and 73.1); draw 3 is the one whose Stage I collapsed. In draws 0, 1 and 4
  every loss is within −1.5 to +1.3 of HSRL. The new losses mostly remove HSRL's bad draws rather than adding
  information. Consistent with this, the run-to-run spread of balanced accuracy drops from 2.8 to 1.2–2.3 points.
- **Collapse.** The interval, worst-case and joint losses never collapse: embedding spread stays at 1.6 ± 0.05, against
  a minimum of 0.15 for HSRL. Supported ordering avoids the collapse in 5/5 draws but still dips to a spread of about
  0.26. Fewer active hinges (the certificate keeps 66% of term-1, 18% of term-2 and 68% of term-3 hinges) is enough
  to soften it, as the random control shows.
- **Secondary metrics.** Calibration improves a little everywhere (Brier −0.2 to −1.0 points). Split-vote accuracy
  rises by 1.0–2.3 points. Pseudo-label precision at equal coverage is unchanged (all differences within ±0.6 points).
  The interval-type losses accept more of the pool at τ = 0.85 (44% against 30%), at proportionally lower precision.
- **Cost.** About 3.5–4.1 min per run. The exact joint solver adds about 10%.
- **Reading.** On MHIST, using the votes in Stage I makes training more stable but not more accurate by the
  pre-registered standard. With 5 draws, effects of about 1–2 points are the smallest we can detect.

**Gleason** (Batch 11): supported ordering with linked, permuted and counts-only votes; folds 0–2 × seeds 0–1, paired
with `hsrl_soft` on the same fold and seed.

| Stage I | bal acc | Δ vs `hsrl_soft` (pts) | runs > 0 | fold means | Stage I collapsed / escaped |
|---|---|---|---|---|---|
| HSRL (`hsrl_soft`, baseline) | 76.1 ± 2.4 | – | – | – | 6/6 / 2/6 |
| supported ordering, linked votes | 78.4 ± 2.4 | +2.3 | 6/6 | +2.2 / +2.7 / +2.0 | 4/6 / 4/6 |
| supported ordering, permuted votes | 77.8 ± 3.0 | +1.7 | 5/6 | +0.4 / +3.2 / +1.5 | 4/6 / 4/6 |
| supported ordering, counts only | 77.9 ± 2.7 | +1.8 | 5/6 | +1.6 / +3.0 / +0.7 | 4/6 / 4/6 |

Supervised with soft labels on the same runs: 78.2 ± 2.6.

- **Pre-registered reading (D45, criterion 4): reader linkage does not matter.** Linked − permuted is +0.6 points,
  positive in 3/6 runs, with fold means +1.8, −0.4 and +0.5 (bar: +1.0, 5/6, all three folds). Linked − counts-only
  is +0.5 (4/6), and permuted − counts-only is −0.1. Accuracy, AUROC, Brier, split-vote accuracy and pseudo-label
  precision at equal coverage tell the same story (all linked − permuted differences within ±0.3 points on average).
  The certificate also keeps almost the same hinges in every mode: term 1 92–93%, term 2 35–38%, term 3 93%.
- **Supported ordering does lift HSRL on Gleason, whatever the votes.** This comparison was reported alongside, not
  pre-registered for Gleason. All three modes gain 1.7–2.3 points of balanced accuracy over `hsrl_soft`. At equal
  coverage the gain is +2.7 points of pseudo-label precision at 70% coverage (5/6), and +11 points of coverage at 90%
  precision (6/6).
- **The mechanism is the collapse.** HSRL collapses in 6/6 runs and escapes only on fold 2. With supported
  ordering, folds 0–1 still collapse but escape at epochs 19–25 in every run. Fold 2 does not collapse at all. The
  escape epochs are nearly identical across the three vote modes. This matches §2 and §4: dropping most term-2 hinges
  lets Stage I escape, and escaping is what helps (§7).
- **It only brings HSRL level with the alternatives.** Supported ordering (linked) − supervised with soft labels is
  +0.3 (4/6). Against HSRL with a 60-epoch Stage I and soft targets, which also escapes, it is +0.6 (4/6).
- **Reading.** On Gleason, supported ordering repairs HSRL's collapse in 30 epochs. But the repair is the same with
  shuffled votes, and it ends level with supervised training. As in the pilot (§9), linking each vote to a named
  pathologist adds nothing measurable.

**Step 2 overall.** On both datasets, annotation-aware Stage I supervision fixes HSRL's training failures (collapse,
bad draws) but adds no measurable information beyond that. On MHIST none of the six losses passes. The certificate
is no better than confidence filtering, and the joint loss is no better than the pairwise one. On Gleason, real reader
linkage is no better than shuffled. Every version ends level with plain supervised training on the same labels.

### 12.13 Follow-ups: ten MHIST draws, an HSRL rerun control, and the certified gap as a margin (D46, D47)

Batches 12–14 (106 runs, none failed). Draws 5–9 were added with the same settings as Batches 6, 7 and 10 (draws 0–4
regenerated byte-identical first). HSRL was retrained on every draw with seed 100 + k (`hsrl_soft_rerun`) to measure how
far a plain rerun moves the score. Supported ordering was run with three margins: `gap`, the base margin × the guaranteed
gap g = L_x − U_y; `gap_shuffled`, the same margins permuted among certified tuples; and `similarity`, 4g. Runs in
`results/mhist_d10/`, `results/mhist_rerun/`, `results/mhist_margin/` and `results/gleason_margin/`. Pre-registered
readings by `analysis/followup_check.py` → `results/followup_check/report.md`. Summaries in `results/mhist_d10_summary/`,
`results/mhist_d10_pseudo_coverage/` and `results/gleason_margin_summary/`.

**MHIST, 10 draws** (balanced accuracy, %). Δ is paired with `hsrl_soft` on the same draw. CI is a 95% t-interval over
draws. All draws share one test set, so the interval covers labelled-set and training variation only.

| Stage I | bal acc | Δ (pts) | draws > 0 | 95% CI | D46/D47 rule | Δ draws 0–4 / 5–9 | collapsed |
|---|---|---|---|---|---|---|---|
| HSRL (`hsrl_soft`, baseline) | 76.8 ± 2.6 | – | – | – | – | – | 2/10 |
| HSRL rerun, other seed | 77.0 ± 2.3 | +0.2 | 7/10 | [−1.2, +1.6] | (noise reference) | −0.1 / +0.5 | 0/10 |
| supported ordering | 77.8 ± 1.6 | +1.0 | 7/10 | [−0.2, +2.3] | no | +0.5 / **+1.6** | 0/10 |
| control: random, same number | 76.8 ± 1.9 | +0.0 | 5/10 | [−1.1, +1.1] | no | −0.2 / +0.2 | 1/10 |
| control: most extreme votes | 77.7 ± 1.9 | +0.9 | 5/10 | [−0.3, +2.1] | no | +1.5 / +0.2 | 0/10 |
| interval | 78.0 ± 1.7 | +1.2 | 6/10 | [−0.3, +2.6] | no | +0.9 / **+1.5** | 0/10 |
| independent worst case | 77.7 ± 1.9 | +0.9 | 7/10 | [−0.3, +2.0] | no | +0.4 / +1.4 | 0/10 |
| joint (exact) | 77.6 ± 2.2 | +0.9 | 8/10 | [−0.4, +2.1] | no | +0.1 / **+1.6** | 0/10 |
| supported, gap margin | 78.1 ± 1.2 | +1.3 | 5/10 | [−0.2, +2.8] | no | +1.2 / +1.4 | 0/10 |
| supported, gap margin shuffled | 77.5 ± 1.6 | +0.7 | 6/10 | [−0.5, +2.0] | no | +0.9 / +0.6 | 0/10 |
| supported, similarity margin (4g) | 78.0 ± 1.6 | +1.2 | 9/10 | [+0.2, +2.3] | **pass** | +1.1 / +1.3 | 0/10 |

Bold in the 0–4 / 5–9 column marks a pass of the 5-draw rule (≥ +1.0, ≥ 4/5). HSRL with hard targets 74.7 ± 3.4;
supervised 10% 75.0 ± 2.3, with soft labels 76.2 ± 2.0.

- **D46.1 (primary, ≥ +1.0 and ≥ 8/10): no D45 loss passes.** Supported ordering has the mean but 7/10 draws; joint
  has 8/10 but +0.85. The certificate beats random selection (+1.0, 8/10, CI [+0.0, +2.0]) but not vote-extremeness
  filtering (+0.2, 5/10), so by criterion 2 it is not credited. Joint − worst case is −0.0 (5/10).
- **D46.2 (replication, draws 5–9 alone):** supported ordering, interval and joint pass the 5-draw rule there, and
  none did on draws 0–4. The confidence control did the opposite (+1.5 → +0.2). Two halves of the same experiment
  disagree about which loss passes. That is what a common effect of about one point, at the edge of what 5 draws can
  detect, looks like.
- **D46.3 (weak draws): attributed to rerun noise.** On HSRL's five weakest draws (2, 3, 4, 8, 9) the six losses gain
  +1.75 points, but a plain rerun of HSRL gains +1.07 on the same draws. The losses beat the rerun by +0.68 (bar +1.0).
  On the other five draws the rerun loses 0.6 points. Most of §12.12's "gains only on weak draws" is regression to the
  mean. HSRL's Stage I collapsed on draws 3 and 9. The rerun, with another seed, came close on draws 3 and 4 (minimum
  spread 0.09 against a collapse threshold of 0.08) but did not cross it.
- **Rerun noise.** Rerun − original HSRL is +0.2 on average, but the paired SD is 1.9 points, the mean absolute
  difference 1.4, and the largest 4.1. A single-draw difference of 2 points between two Stage I losses is within
  reseeding noise.
- **D46.4 (secondary): HSRL is still level with supervised training.** Hard targets −0.3 (6/10), soft +0.6 (6/10).
- **D47.1–2: the margin itself adds nothing.** The gap margin does not pass (+1.3, 5/10), and it does not beat fixed
  margins (+0.3, 5/10) or its shuffled control (+0.6, 6/10). The similarity margin passes against HSRL (+1.2, 9/10,
  CI excludes 0), but it is +0.2 over fixed margins (7/10). Its pass is the common one-point shift crossing the count
  rule, not an effect of the margin. It is one pass among nine variants tested against the same baseline.
- **Exploratory (not pre-registered): votes vs no votes.** The eight variants that use the votes to choose or weight
  hinges all land +0.7 to +1.3 above `hsrl_soft` (pooled +1.0; +0.9 against the mean of HSRL and its rerun). Random
  selection lands at +0.0. Extreme-vote filtering beats random by +0.9 (8/10). So the votes do seem to tell Stage I which
  hinges to keep, by about one point. The certificate, the joint formulation and the gap margin add nothing over
  the simplest use of them.
- **Exploratory: against supervised training.** HSRL with soft targets is +0.6 over supervised training with soft
  labels (6/10). The vote-informed variants are +1.3 to +1.9 over it (supported ordering, gap and similarity margins
  9/10), random selection +0.6 (7/10). On MHIST this is the first HSRL version clearly ahead of supervised training
  on the same labels. On Gleason the same comparison was +0.3 (4/6, §12.12), and it is not pre-registered on
  either dataset.
- **Stability holds.** No vote-informed loss collapses (HSRL 2/10). The draw-to-draw SD falls from 2.6 to 1.2–2.2
  points, and the worst draw rises from 73.1 to 73.6–76.4. Pseudo-label precision at 70% coverage rises by 0.4–1.0
  points (rerun +0.0), and coverage at 90% precision by 1–4 points (rerun +1.0).

**Gleason, linked votes, gap margin** (folds 0–2 × seeds 0–1, paired with `supported_linked`).

| Stage I | bal acc | Δ vs fixed margins | runs > 0 | fold means | collapsed / escaped |
|---|---|---|---|---|---|
| HSRL (`hsrl_soft`) | 76.1 ± 2.4 | – | – | – | 6/6 / 2/6 |
| supported ordering, fixed margins | 78.4 ± 2.4 | – | – | – | 4/6 / 4/6 |
| supported ordering, gap margin | 77.2 ± 3.6 | −1.2 | 1/6 | −2.1 / +0.6 / −2.2 | 4/6 / 4/6 |

- **D47.3: no, and the gap margin is worse.** It loses 2 points on folds 0 and 2 and is +1.1 over HSRL (4/6), against
  +2.3 for fixed margins. Collapse and escape epochs are unchanged (escape at 20–26 against 19–25). The embedding
  ends less spread out (1.27 against 1.58), consistent with smaller margins.

**Reading.** Ten draws sharpen the Step 2 picture without changing it. Using the votes in Stage I steadies training
(no collapse, lower variance, better worst case) and may add about one point of balanced accuracy on average. That
effect is consistent in sign, but only one of nine variants clears the pre-registered bar, and it is the size of
a reseed. The specific annotation-aware ideas (the certificate, the joint four-image bound, the gap as a margin)
add nothing over simple vote-extremeness filtering. Pinning down a one-point effect would take about 20–25 draws
(95% CI about ±0.8). On MHIST the vote-informed versions end about 1.5 points above supervised training with soft
labels (exploratory). On Gleason they end level with it.

### 12.14 Can any protocol reproduce the paper's MHIST table? (D48)

The professor asked us to use the paper's numbers as the baseline. §12.6 and §12.10 changed one protocol detail at a
time, and none closed the gap. This batch tests combinations, judged against the paper's whole 10% table (HSRL, w/o
Stage I, triplet only), not the headline alone. The conditions and the pass rule were fixed in D48 before running.
Batch 15 has 60 new runs (`results/mhist_paperproto/`). Supervised 100% and some A_off runs are reused after checking
that their splits are identical. Verdict: `results/mhist_paper_protocol_summary/verdict.md`.

- **A**: 10% of *all* 3,152 images labelled (315). This is one reading of the paper's text, which does not say 10% of
  what. `_rs` uses the D43 random split; `_off` uses the official split.
- **B**: A's runs, scored at the epoch with the highest *test* accuracy. Invalid as a protocol; it bounds what
  test-set model selection could add.
- **C**: A plus the 977 test images in the unlabelled pool that Stage III pseudo-labels. Only paths are listed, with
  no labels or votes. Invalid as an inductive protocol; it tests transductive training.
- **Match rule**: a mean within 2.0 points of the paper's value.

Test accuracy, mean ± SD over 5 draws (✓ = within 2.0 points of the paper):

| condition | HSRL | w/o Stage I | triplet only | supervised 10% | supervised 100% |
|---|---|---|---|---|---|
| official (ours, §12) | 77.6 ± 2.2 | 73.7 ± 1.4 | 78.3 ± 1.9 | 76.7 ± 2.8 | 84.5 ± 1.6 ✓ |
| A_rs | 83.8 ± 2.0 | 76.4 ± 1.5 | 84.1 ± 1.1 ✓ | 83.9 ± 1.2 | 88.3 ± 0.8 |
| B_rs (test-epoch pick) | 84.2 ± 1.8 | 78.2 ± 0.9 | 84.4 ± 1.1 ✓ | ≥ 83.9 | ≥ 88.3 |
| C_rs (test images in pool) | 84.3 ± 1.9 ✓ | 77.7 ± 1.1 | 84.6 ± 1.2 ✓ | 83.9 | 88.3 |
| A_off | 80.1 ± 2.5 | 74.9 ± 0.9 | 79.7 ± 2.5 | 79.1 ± 2.4 | 84.5 ± 1.6 ✓ |
| C_off | 80.3 ± 2.6 | 75.6 ± 1.7 | 80.5 ± 2.4 | 79.1 | 84.5 ✓ |
| paper | 86.18 | 81.17 | 83.42 | – | 86.0 |

Paired within each condition (same draw; accuracy points, draws with a positive difference):

| condition | HSRL − w/o Stage I | HSRL − triplet only | supervised 100% − HSRL | HSRL − supervised 10% |
|---|---|---|---|---|
| official | +3.8 (5/5) | −0.7 (2/5) | +6.9 (5/5) | +0.8 (3/5) |
| A_rs | +7.3 (5/5) | −0.3 (2/5) | +4.5 (5/5) | −0.1 (2/5) |
| C_rs | +6.6 (5/5) | −0.4 (1/5) | +4.0 (5/5) | +0.4 (3/5) |
| A_off | +5.3 (5/5) | +0.4 (2/5) | +4.3 (4/5) | +1.0 (4/5) |
| C_off | +4.8 (5/5) | −0.2 (2/5) | +4.1 (4/5) | +1.2 (4/5) |
| paper | +5.0 | +2.8 | −0.2 | – |

- **Verdict (pre-registered rule 3): no tested protocol reproduces the paper's 10% table.** C_rs reaches the headline
  only. HSRL lands 1.9 points below 86.18, inside the 2.0 tolerance by 0.1. B_rs misses by 0.02 (84.16). With six
  conditions compared, a single number this close to the line is expected by chance (D48 caveat). The ablations miss
  everywhere. w/o Stage I stays 3.0–7.5 points below the paper's 81.17 in every condition.
- **Where the HSRL level gap goes.** Our protocol gives 77.6. Labelling 10% of all images adds +2.5 (A_off). A random
  split adds +4.6 (D43). Both together add +6.2 (A_rs, 83.8). The test-epoch pick adds +0.4 more, and test images in the
  pool add +0.5 (CI +0.05 to +0.98, 4/5; +0.2 on the official split). So test-set use explains little. About 2 points
  stay unexplained under every protocol we tried.
- **The paper's pattern does not appear under any protocol.** Stage I's gain is reproduced: HSRL − w/o Stage I is +3.8
  to +7.3 (5/5 in every condition; paper +5.0). Part of that gain may come from the ablation's unconverged Stage II
  classifier (§12.8). Two parts are not reproduced. HSRL over triplet-only is −0.7 to +0.4 everywhere
  (paper +2.8). Full supervision stays 4.0–6.9 points above HSRL (paper −0.2).
- **Protocol changes lift supervised training as much as HSRL.** In A_rs, the closest legitimate protocol, supervised
  10% scores 83.9 and HSRL 83.8 (paired −0.1, 2/5). On balanced accuracy HSRL is lower: −1.7, 0/5 draws, CI −2.8 to −0.6.
- **Macro F1 (not the pre-registered metric) inverts the picture.** In A_rs and C_rs the two ablations fall within 2
  points of the paper (w/o Stage I 73.7–74.7 vs 75.65; triplet 81.7–82.1 vs 80.48). HSRL does not (80.8–81.4 vs 83.98).
  No condition matches all three on either metric.
- **Checks.** In every C run, the Stage I weights and Stage II test predictions are identical to the paired A run
  (5/5 each). The C pool therefore changed Stage III only, and reruns are deterministic. In C, Stage III accepts 68–77%
  of the test images for HSRL and triplet (precision 0.87–0.91 against the hidden labels), and 26–32% for w/o Stage I.
- **Post-run fix (wording only).** The automatic reading line in `verdict.md` first counted a headline-only match as
  "consistent with the paper". It now applies rule 3 as written, which judges the 10% table. The numbers are unchanged:
  `verdict_per_run.csv` is byte-identical.

**Reading (D48 rule 3).** No protocol we can construct reproduces the paper's MHIST table. The paired comparisons on our
protocol stay the evidence. The closest legitimate protocol, A_rs, closes most of the level gap (HSRL 83.8 vs 86.18).
It lifts supervised training just as much, though, and leaves HSRL level with it. Using the test set (B, C) adds under
one point. So the paper's 86.18 cannot be explained by test-set model selection or transductive pseudo-labelling of
the kind tested here. The parts of the paper's table that resist reproduction are relative ones: HSRL beating triplet-only
by 2.8 and matching full supervision. No protocol change moves those, because each condition compares the methods
on the same split and labels. Only the authors' split and code can settle them.

### 12.15 The plan's remaining items on MHIST (D49)

Batch 16 (110 runs, none failed; `results/mhist_plan/`) covers what plan §5–§7 still left open on MHIST:
- two simpler ways to use the votes: agreement weighting, and InML (plan ref. [3]);
- the term-2 decision;
- removing only the contradicted constraints;
- the LP relaxation of the joint loss;
- the pseudo-label threshold.

Setup and checking:
- Ten draws, soft Stage II targets, everything else as D45.
- Definitions and readings were fixed in D49 before running.
- Readings by `analysis/plan_mhist_baselines_check.py` → `results/mhist_plan_summary/verdict.md`.
- All 185 runs used were re-scored from their saved test predictions; the largest difference is 0.005 points.
- Precision at 70% coverage was recomputed from the saved pool predictions; it is identical.

Balanced accuracy, %, mean ± SD over 10 draws.
- Δ is paired with `hsrl_soft` on the same draw. CI is a 95% t-interval over draws, all of which share one test set.
- Precision at 70% coverage is measured on the unlabelled pool against its hidden labels, as a diagnostic only.

| Stage I | bal acc | Δ (pts) | draws > 0 | 95% CI | collapsed | prec. at 70% cov. |
|---|---|---|---|---|---|---|
| HSRL (`hsrl_soft`, baseline) | 76.8 ± 2.6 | – | – | – | 2/10 | 91.1 |
| HSRL, same number of hinges dropped at random | 76.4 ± 2.2 | −0.4 | 6/10 | [−1.5, +0.8] | 2/10 | 91.0 |
| HSRL without term 2 | 76.5 ± 1.8 | −0.3 | 3/10 | [−1.4, +0.7] | 0/10 | 91.4 |
| InML (Huai et al. 2018) | 77.2 ± 1.8 | +0.4 | 6/10 | [−1.1, +1.8] | 0/10 | 91.5 |
| supported ordering, term 2 unfiltered | 77.3 ± 2.0 | +0.5 | 5/10 | [−0.5, +1.5] | 0/10 | 91.4 |
| HSRL, contradicted hinges dropped | 77.4 ± 1.6 | +0.6 | 6/10 | [−0.4, +1.6] | 2/10 | 91.2 |
| agreement weighting | 77.5 ± 1.8 | +0.7 | 6/10 | [−0.7, +2.0] | 1/10 | 91.4 |
| supported ordering (D45) | 77.8 ± 1.6 | +1.0 | 7/10 | [−0.2, +2.3] | 0/10 | 91.9 |
| interval (D45) | 78.0 ± 1.7 | +1.2 | 6/10 | [−0.3, +2.6] | 0/10 | 91.8 |

Supervised 10% with soft labels: 76.2 ± 2.0.

- **D49.1–2: the plan's losses do not beat the simpler or the published way of using the votes.**
  - Agreement weighting weights each hinge by how unanimous its images' votes are. It lands +0.7 over HSRL (6/10).
  - InML lands +0.4 (6/10). Neither passes.
  - None of the four D45 losses beats either of them by the rule. The largest margin is interval over InML, +0.8
    (7/10).
  - All vote-using variants end within 1 point of each other (77.2–78.0).
- **D49.3: term 2.**
  - Removing term 2 alone does not help with soft targets (−0.3, 3/10; with hard targets +0.8, 4/10), although it
    removes the collapse (0/10 against 2/10).
  - Supported ordering beats HSRL without term 2 (+1.3, 9/10, CI [+0.2, +2.5]). This passes, so the certificate is
    credited beyond dropping term 2.
    - Part of that margin comes from the no-term-2 variant sitting 0.3 below HSRL.
    - Supported − HSRL itself is +1.0 (7/10) and does not pass.
  - Keeping term 2 on every tuple as an unfiltered regulariser gives −0.5 against filtering it (2/10). By the rule
    that is "no measurable effect"; the "hurts" bar is −1.0.
  - So MHIST does not decide the plan's choice between keeping term 2 as a regulariser and filtering it. Filtering is
    marginally ahead.
- **D49.4: contradicted constraints, not credited.**
  - On MHIST only term 2 is ever contradicted. Dropping those hinges removes 11% of term-2 hinges at the last epoch
    (kept 0.893; random control 0.884).
  - Pseudo-label precision at 70% coverage moves by +0.2 against HSRL and +0.3 against the random control (bar +1.0,
    6/10 each).
  - On balanced accuracy, dropping the contradicted hinges beats dropping the same number at random by +0.96 (8/10,
    CI [+0.2, +1.8]). That is 0.04 short of the bar. Against HSRL it is +0.6 (6/10).
  - Collapse is unchanged (2/10), so the contradicted hinges are not what causes it.
- **D49.5: the LP relaxation is a free speed-up.**
  - joint_relax − joint is +0.5 (4/5), under the 1.0 bar.
  - D44 found the two give the same loss value on every MHIST tuple, yet the test predictions differ on all 5 draws
    after Stage II. The relaxed solver's choice among tied allocations changes the gradient enough to change the
    trajectory.
  - The size of the change is within rerun noise (paired SD 1.9, §12.13).
  - Stage I is 36% faster per epoch with the relaxation.
- **D49.6: threshold.**
  - Supported − hsrl_soft is +1.5 at τ = 0.70 (8/10, passes), +1.0 at 0.85 (7/10), and +0.0 at 0.95 (3/10).
  - All three have the same sign, so the result is "robust to τ" by the pre-registered wording, but its size is not:
    at 0.95 the difference is gone.
  - The Stage II models are identical across τ (40/40), and after Stage II supported ordering is +0.7 ahead (6/10).
    Stage III widens the gap at 0.70, keeps it at 0.85, and erases it at 0.95, where only 4–5% of the pool is
    pseudo-labelled.
  - Stage III still adds +2.2 to +2.9 points at τ = 0.95 with almost no pseudo-labels. This fits §12.8: much of Stage
    III's gain is extra training of an unconverged classifier on the labelled images.
  - Plain HSRL is worse at 0.70 (75.6) than at 0.85 (76.8).
  - No τ is chosen from these results.
- **Checks.**
  - Stage II test predictions of every τ run equal those of its τ = 0.85 run (40/40).
  - InML enforces 91% of the (a; p, n) and (a; p, c) triplets and 47% of (a; n, c). n and c share a class, and their
    vote fractions are equal about half the time.

**Reading.** There are two passes among about 20 judged comparisons, against about 0.2 expected by chance. Both are
of the familiar kind: supported ordering ends 1.3–1.5 points above a no-vote HSRL variant.
- Batch 16 sharpens §12.13. Using the votes in Stage I helps by about one point however it is done: weighting, InML,
  filtering, certification or interval bounds.
- The plan's own constructions do not beat the simple or the published ways.
- Removing the contradicted constraints does not change pseudo-label quality.
- The relaxation is a free speed-up.
- How large the supported-ordering gain is depends on τ, through Stage III.

### 12.16 Supported-order sampling (D50)

Plan §5 asks for sampling changes after the fixed-sampling comparisons, and for "the same sampling applied to the
original structural loss". Batch 17 has 20 runs, none failed, in `results/mhist_sampling/`.
- In each tuple, p is HSRL's own choice.
- n and c are the nearest and second-nearest different-class images whose ordering the votes certify
  (L_ap > U_an). Terms 1 and 3 are therefore certified on every tuple.
- `sampled` applies HSRL's original loss to these tuples. `sampled_interval` applies the interval loss to their six
  pairs.
- Anchors with fewer than two certified negatives get no tuple. That leaves 85% of anchors with a tuple at the last
  epoch.
- Ten draws, soft Stage II targets, everything else as D45.
- The design and readings were fixed in D50 and amended before any Batch 17 run.
- Readings: R7 in `results/mhist_plan_summary/verdict.md`.
- All 20 runs were re-scored from their saved predictions; the largest difference is 0.005 points.

| Stage I | sampling | loss | bal acc | after Stage II | collapsed | prec. at 70% cov. |
|---|---|---|---|---|---|---|
| HSRL (`hsrl_soft`) | HSRL's mining | HSRL | 76.8 ± 2.6 | 73.8 | 2/10 | 91.1 |
| supported ordering | HSRL's mining, uncertified hinges dropped | HSRL | 77.8 ± 1.6 | 74.5 | 0/10 | 91.9 |
| interval | HSRL's mining | interval | 78.0 ± 1.7 | 76.0 | 0/10 | 91.8 |
| `sampled` | certified negatives | HSRL | 76.5 ± 2.6 | 73.8 | 0/10 | 91.5 |
| `sampled_interval` | certified negatives | interval | 78.3 ± 1.8 | 76.2 | 0/10 | 91.6 |

Paired by draw (pre-registered rule: ≥ +1.0 and ≥ 8/10):

| comparison | Δ bal acc | draws > 0 | 95% CI | rule | Δ prec. at 70% cov. |
|---|---|---|---|---|---|
| `sampled` − `hsrl_soft` (choosing tuples by the votes) | −0.3 | 4/10 | [−1.5, +0.9] | no | +0.5 (8/10) |
| `sampled` − supported (choosing vs filtering) | −1.4 | 3/10 | [−2.6, −0.1] | no | −0.3 (4/10) |
| `sampled_interval` − `sampled` (new vs original loss, same sampling) | +1.8 | 8/10 | [+0.0, +3.6] | **pass** | +0.0 (4/10) |
| `sampled_interval` − interval (what the sampling adds) | +0.3 | 7/10 | [−0.7, +1.3] | no | −0.2 (4/10) |

- **Choosing tuples by the votes does not help HSRL's loss.**
  - With the original loss, vote-sampled tuples are level with HSRL (−0.3).
  - They are worse than filtering HSRL's own tuples (−1.4, 3/10; the CI excludes 0 on the negative side).
  - They do remove the collapse (0/10).
- **Plan §5's comparison passes: under the same sampling, the interval loss beats the original loss** (+1.8, 8/10).
  - The CI's lower bound is +0.00, so this is a narrow pass.
  - The gap is already there after Stage II (+2.3, 8/10).
- **The sampling adds nothing for the interval loss.** `sampled_interval` − interval is +0.3 (7/10).
  - `sampled_interval` has the highest mean of any configuration so far (78.3), but it is level with the interval
    loss on HSRL's own tuples.
  - The pass therefore says that HSRL's loss does badly on vote-sampled tuples. It does not say that sampling helps.
- **Pseudo-labels:** precision at 70% coverage moves by at most 0.5 points in any comparison.
- **Why `sampled` does worse (observation, not tested as a cause).**
  - The certified negatives are easy. By the last Stage I epoch, 17% of term-1 and 2% of term-3 hinges are still
    active, against 29% and 6% for HSRL.
  - Most of the remaining gradient comes from term 2 (39% active). Term 2 is left unfiltered in this design.
  - A votes-only check on draws 0–4 does not support a second explanation. Term 2 is not much more often
    contradicted when n and c are certified negatives: 18–24%, against 15–22% for any pair of different-class
    images, uniform over candidates.

**Reading.** Plan §5's sampling step does not improve on the fixed-sampling results of §12.12–12.15.
- Choosing tuples by the votes neither helps HSRL's loss nor adds to the interval loss.
- The one pass compares two losses under vote sampling: the interval loss holds up there, and HSRL's loss does not.
- Over all MHIST batches, the interval loss (78.0 on HSRL's tuples, 78.3 on vote-sampled ones) is the strongest
  annotation-aware variant. It is still within the one-point band of the simple vote baselines in §12.15.

### 12.17 Where the paper's MHIST comparison rows come from (review 2026-11-10, no training)

**The paper's MHIST baselines are not its own runs.**
- Every comparison row of the paper's Table 2 is identical to the digit to Table 3 of Path-CLIP (Lai et al., ECCV
  2024): supervised 100% (86.0 ± 0.36 / 84.8 / 83.5 / 84.1), FixMatch (70.5), DASH (70.2), FlexMatch (73.1) and
  Path-CLIP (74.8). The standard deviations match too.
- Path-CLIP's experiments use a ResNet-50 vision encoder.
- They evaluate on the official hold-out test set. In their supplementary, zero-shot CLIP predicts SSA for every
  image (recall 100%) and scores 36.9%, which is the official test set's SSA share (36.8%).
- Our §12 statement "the full-label pipeline reproduces the paper (84.5 vs 86.0)" therefore matched Path-CLIP's
  ResNet-50 number, not a run of the HSRL authors.

**The paper's HSRL row appears to come from another test set.**
- In a binary task, accuracy and macro recall fix both class recalls once the test set's class mix is known. Macro
  precision and F1 then follow.
- The paper's HSRL row (86.18 / 84.34 / 83.84 / 83.98) is consistent with an SSA share of about 32%. A random split
  of all images gives 31.4%; the official test set has 36.8%.
- The same calculation on our own official-test results returns 37–38%, so the method recovers the right share.
- This is an inference from means of three runs, so it is suggestive, not proof. Together with §12.14, it suggests
  the table compares HSRL on an easier split with ResNet-50 baselines on the official one. Only the authors' split
  can settle it.

**How good can a 10% model be on MHIST? Pathologist reference from the released vote counts** (official test set,
evaluation only):
- An average pathologist agrees with the majority of the other six on 78.1% of test images. Against the seven-reader
  majority, which includes their own vote, it is 82.9%.
- A new panel of seven would repeat the majority label on about 85–92% of images (84.8% with a uniform prior on each
  image's SSA rate, 91.8% with the plug-in rate).
- 16.8% of test images are 4–3 splits. On them every 10% method scores about 55–59%, and full supervision 64.5%.
- So our 10% models (77–81% accuracy) are already at the level of a single pathologist against a majority. Little
  room is left on the majority label.

### 12.18 Vote-preserving Stage III, "pseudo-votes" (D51)

Batch 18 has 90 runs in `results/mhist_votes/`, none lost. The first run failed on host memory while I ran tests
beside it, and was redone unchanged.

HSRL's Stage III discards the vote information twice: it uses hard targets for the labelled images, and hard
pseudo-labels above τ = 0.85, which also leaves the ambiguous pool images out. The method, `pv_all`, changes Stage III
only:
- soft labelled targets;
- the Stage II model's own probabilities as soft targets for every pool image;
- no threshold.

The controls change one thing at a time.

Setup and checking:
- Ten draws. Stage I is reused from each draw's HSRL or interval run, so every HSRL-based run differs from its
  reference in Stage III only. Stage II test predictions are identical to the reference in 70/70 runs, and the
  supervised stage of the `supsoft` runs in 20/20.
- Readings by `analysis/pseudo_votes_check.py` → `results/mhist_pseudo_votes_summary/verdict.md`, rules fixed in D51.
- All 160 new runs of Batches 18–20 re-score from their saved predictions to within 0.00005 of `metrics.json`. The
  headline differences were recomputed by a second script.

Means over 10 draws. BA = balanced accuracy. SB = soft Brier against the SSA vote share (lower = follows the votes
more closely). True test SSA share: 36.8%.

| Stage III | BA | acc | SB | predicted SSA % | acc on 4–3 splits |
|---|---|---|---|---|---|
| supervised, soft labels (no Stage III, reference) | 76.2 | 78.3 | 0.068 | 35.1 | 56.5 |
| HSRL `hsrl_soft` (hard targets, τ = 0.85) | 76.8 | 77.2 | 0.088 | 41.4 | 56.4 |
| soft labelled targets only, no pool (`pv_none`) | 75.7 | 75.7 | 0.075 | 43.0 | 54.8 |
| + hard pseudo-labels at 0.85 (`pv_softlab`) | 76.5 | 77.0 | 0.078 | 41.3 | 55.6 |
| + soft pseudo-labels at 0.85 (`pv_softpseudo`) | 75.5 | 76.9 | 0.073 | 38.1 | 56.3 |
| + soft pseudo-labels, whole pool (`pv_all`, the method) | 74.3 | 77.1 | 0.071 | 32.9 | 58.2 |
| same, sharpened T = 0.5 (`pv_all_sharp`) | 75.2 | 77.9 | 0.074 | 33.0 | 58.6 |
| HSRL's rule on the whole pool (`hard_all`) | 75.1 | 77.9 | 0.095 | 32.8 | 58.3 |
| supervised soft, then Stage III without pool (`supsoft_none`) | 76.5 | 78.4 | 0.068 | 35.8 | 57.0 |
| supervised soft, then pseudo-votes (`supsoft_pv_all`) | 76.7 | 78.8 | **0.066** | 34.7 | 57.5 |
| interval Stage I (hard Stage III, reference) | 78.0 | 78.8 | 0.088 | 39.5 | 56.1 |
| interval Stage I + pseudo-votes (`interval_pv_all`) | 77.3 | 78.7 | 0.067 | 37.4 | 57.0 |

- **R1, the main reading: fails.**
  - `pv_all` − `hsrl_soft`: SB better (−0.017, 10/10 draws) but BA loss (−2.5, 2/10 higher, CI [−4.0, −0.9]).
  - The rule needed SB better without a BA loss.
- **Why balanced accuracy falls: the class mix of the pool.**
  - The pool has the training partition's mix (29% SSA). Training on all of it moves the predicted SSA share from 41%
    to 33%. HSRL's own rule on the whole pool does the same (`hard_all`, −1.7).
  - Plain accuracy does not move (77.1 vs 77.2). SSA recall falls, and that is what balanced accuracy weights.
  - Part of `hsrl_soft`'s balanced accuracy came from over-predicting SSA (41% against a true 36.8%), the soft-target
    shift of §12.3.
  - The whole-pool variants are the best of all on the hardest images: 58.2–58.6% on 4–3 splits, against 56.4%.
- **R2, does the unlabelled pool add anything: no.**
  - `pv_all` − `pv_none` is a BA loss (−1.3). `supsoft_pv_all` − `supsoft_none` changes nothing (+0.1).
  - Soft labelled targets alone already give most of the SB improvement (`pv_none` − `hsrl_soft` −0.013, 10/10).
- **R3, against plain soft-label training: nothing beats it by the rule.**
  - `interval_pv_all` comes closest: +1.1 BA (7/10) and the same SB (0.067 against 0.068).
  - `supsoft_pv_all` has the lowest SB of any model so far (0.066) and +0.5 BA (7/10).
- **R4, components.**
  - Soft labelled targets: SB better, BA unchanged.
  - Soft pseudo-labels at 0.85: BA −1.0 (0/10 higher, CI excludes 0; just short of the loss rule).
  - Whole pool: BA loss. Sharpening: +0.9 BA (8/10).
  - Against `hard_all`, pseudo-votes keep the votes: SB −0.023, 10/10.
- **R5, with the interval Stage I.** `interval_pv_all` − `pv_all` is a BA gain (+3.0, 9/10). `interval_pv_all` −
  `interval` is BA unchanged (−0.7) with SB better (−0.021, 10/10).
  - It is the only variant that keeps the predicted SSA share near the truth (37.4%).
  - It is the best-balanced HSRL model so far: accuracy and balanced accuracy of the interval loss, and the vote
    tracking of soft-label training.

**Reading.** Keeping the votes through Stage III does what it should for the votes: models end up following the
pathologists' vote share as closely as soft-label training does. It does not improve the majority-label diagnosis,
and the unlabelled pool adds nothing measurable on top. The balanced-accuracy loss of the HSRL version comes from
the pool's class mix, not from the soft targets. With the interval Stage I, the class mix stays right and nothing is
lost.

### 12.19 One output per pathologist on Gleason: real vs shuffled reader identities (D52)

Batch 19 has 60 runs in `results/gleason_readers/`: 3 folds × 5 seeds × 2 models × 2 identity versions, none failed.
Instead of one output for the vote share, the model predicts each pathologist's own vote.
- `heads`: a separate output per pathologist.
- `bias`: one shared output with a per-pathologist scale and bias.
- Prediction: the mean over pathologists, with no reader information about the test patch.
- Matched baseline: soft-label supervised training with the same schedule, patches, seed and batch order. It is this
  model with every pathologist tied to one output.
- Shuffled identities: votes reassigned within each patch, redrawn per seed.
- Readings by `analysis/per_pathologist_check.py` → `results/gleason_per_pathologist_summary/verdict.md`.

| model | identities | BA | acc | acc split-vote | Brier | SB | per-reader log loss |
|---|---|---|---|---|---|---|---|
| supervised, hard labels | – | 78.1 | 79.3 | 66.2 | 0.171 | 0.138 | 0.968 |
| supervised, soft labels (tied) | – | 78.1 | 79.9 | 65.5 | 0.142 | 0.103 | **0.541** |
| one head per pathologist | real | 78.7 | 80.2 | 66.8 | 0.143 | 0.106 | 0.661 |
| one head per pathologist | shuffled | 78.6 | 80.1 | 66.7 | 0.142 | 0.104 | 0.709 |
| shared output + per-pathologist bias | real | **78.8** | 80.0 | 66.1 | 0.143 | 0.105 | 0.602 |
| shared output + per-pathologist bias | shuffled | 78.2 | 79.9 | 65.3 | 0.143 | 0.103 | 0.558 |

- **R1: reader models do not beat soft-label training by the rule.**
  - One head per pathologist: +0.6 BA, 12/15 pairs higher, CI [+0.1, +1.1]. The fold means are +1.1 / +0.7 / −0.1,
    and the mean misses the +1.0 bar.
  - Per-pathologist bias: +0.6 (9/15). Neither changes calibration.
- **R2: real identities change something measurable, but small.**
  - In the bias model, real − shuffled is +0.6 BA in 14/15 pairs and in all three folds, CI [+0.4, +0.8]. That is
    consistent and clear of zero, but under the +1.0 bar.
  - In the heads model it is +0.1 (8/15).
  - With one head per pathologist, real identities predict each pathologist's own test votes better than shuffled
    ones: per-reader log loss −0.048, lower in 15/15.
  - This is the first measurable effect of reader linkage in the project. Every pairwise-agreement use of linkage
    was null (§9, §12.12).
- **R4: the model finds Map1's bias, as expected before running.** Learned bias toward G4/5, mean of 15 runs:

  | pathologist | real identities | shuffled |
  |---|---|---|
  | Map1 | 1.64 | 0.40 |
  | Map2 | 0.67 | 0.46 |
  | Map3 | 0.17 | 0.32 |
  | Map4 | 0.02 | 0.43 |
  | Map5 | −0.44 | 0.35 |
  | Map6 | −0.47 | 0.42 |

  The run-to-run SD of Map1's bias is 0.04. Shuffling the identities removes the pattern, as it must. This matches §8
  (Map1 grades up) from a completely different angle.
- **But the per-pathologist outputs are overconfident.**
  - Every reader model predicts the individual pathologists' votes worse than the tied soft-label model (0.60–0.71
    against 0.54).
  - The per-pathologist parameters fit the ~100–470 labelled votes of each pathologist too sharply (learned scales
    0.8–2.7).
  - So identity carries real information about who votes how, but a model with this many free parameters per
    pathologist does not turn it into better predictions of those votes.

**Reading.** Modelling each pathologist directly is the first use of reader identity in this project that gives a
consistent signal. It recovers Map1's known upgrading (bias 1.64 against at most 0.67 for the others). It gives a
small, consistent balanced-accuracy edge over shuffled identities (+0.6, 14/15). The diagnosis gain over plain
soft-label training stays under one point.

### 12.20 FixMatch with our backbone on MHIST (D53)

Batch 20 has 10 runs in `results/mhist_fixmatch/`, all completed.
- FixMatch (Sohn et al. 2020) with our EfficientNet-B2, data, splits, augmentation and evaluation.
- FixMatch defaults where they fit: τ = 0.95, λ_u = 1, RandAugment plus erasing.
- 32 labelled and 32 pool images per step, 1,800 steps, constant AdamW lr 1e-4, last step evaluated.
- The batch size and step count were set by the pre-registered memory and time rule. Nothing was tuned.
- Readings by `analysis/fixmatch_check.py` → `results/mhist_fixmatch_summary/verdict.md`.

| method | BA | acc | macro F1 | SB | predicted SSA % |
|---|---|---|---|---|---|
| supervised, hard labels | 75.0 | 77.3 | 75.3 | 0.123 | 34.6 |
| supervised, soft labels | 76.2 | 78.3 | 76.4 | 0.068 | 35.1 |
| HSRL, paper settings | 74.7 | 77.5 | 75.0 | 0.109 | 32.8 |
| HSRL, soft Stage II | 76.8 | 77.2 | 76.0 | 0.088 | 41.4 |
| **FixMatch, our backbone** | **78.3** | **81.0** | **78.9** | 0.119 | 32.2 |
| paper: FixMatch (from Path-CLIP, ResNet-50) | – | 70.5 | 69.1 | – | – |
| paper: HSRL | – | 86.18 | 83.98 | – | – |

- **R1: FixMatch beats supervised training with hard labels: +3.3 BA, 9/10 draws, CI [+0.8, +5.8] (passes).**
  Against soft-label supervised training it is +2.1 BA and +2.7 accuracy (7/10, misses the rule).
- **R2: with a matched backbone and evaluation, the paper's ordering reverses.**
  - FixMatch beats HSRL in 10/10 draws: +3.5 BA and +3.5 accuracy. HSRL with soft Stage II is also behind (−1.5 BA,
    2/10).
  - In the paper, HSRL beats FixMatch by 15.7 accuracy points. That FixMatch row is Path-CLIP's ResNet-50 (§12.17).
- **R3:** the pseudo-votes models are also behind FixMatch on balanced accuracy (−1.6 to −3.9).
- **Best accuracy so far:** 81.0% on the official test set, the best of any 10% method we have run on the official
  split (draws 74.9–85.2).
- **Caveats.**
  - FixMatch costs more compute: 687 s per run against 208 s for HSRL with its own Stage I.
  - It is far from its usual length (1,800 steps against 2^20 on CIFAR), so it may be under-trained, not overtrained.
  - Its predictions are poorly matched to the votes (SB 0.119, close to hard-label supervised training).
  - Pseudo-labels: 90% of the pool is above τ by the end, 24% of it SSA, against 29% in the training partition.

**Reading.** A standard semi-supervised method with our backbone, run with default settings, beats HSRL clearly on
the paper's own benchmark and metric. The paper's headline comparison mixes backbones and probably test sets
(§12.17). On a matched comparison, HSRL is not ahead of the semi-supervised state of the art; it is about 3.5 points
behind it.

### 12.21 Frozen pathology foundation-model features on 100 MHIST draws (D54, exploratory pilot)

The D40 frozen-feature pilot, with the same heads, probe and tuples, on 100 labelled draws (draws 0–9 identical to
the main ones), one seed each. Two feature sets:
- Phikon: Owkin's iBOT ViT-B/16 trained on TCGA, through the public timm port. The gated models need a Hugging Face
  login and were not used.
- ImageNet EfficientNet-B2 as reference.

Results in `results/pilot_fm_mhist/`, `results/pilot_in_mhist_d100/` and `results/foundation_model_pilot_summary/verdict.md`. All
1,000 saved prediction sets re-score exactly.

| features | linear probe, hard | linear probe, soft | HSRL terms 1+3 head | interval head | worst-case head |
|---|---|---|---|---|---|
| ImageNet EfficientNet-B2 | 72.0 | 68.5 | 71.6 | 73.4 | **73.6** |
| Phikon | 69.1 | 66.1 | 69.5 | 71.9 | 71.7 |

Balanced accuracy, mean over 100 draws.

- **Pre-registered criterion: not met on either feature set.**
  - The criterion is ≥ +1 point over the best baseline in ≥ 80/100 draws.
  - The interval head reaches it in 70/100 draws on Phikon, mean +2.4, CI [+1.9, +2.9]. On ImageNet it is 63/100,
    mean +1.4, CI [+1.1, +1.8].
  - With 100 draws the interval and worst-case heads are clearly better than the probes (CIs exclude 0). They are not
    better by the pre-registered margin in enough draws.
- **Phikon came out below ImageNet with every head, by 1.5–2.9 points (16–28/100 draws higher).** That is probably
  not the features.
  - With all 2,175 training labels and standardised features, a logistic probe gives Phikon 79.7 and ImageNet 79.3.
    This was a diagnostic only.
  - Phikon's raw features have about 5× the spread of the ImageNet ones (SD 1.75 against 0.34). The pilot uses raw
    features, with learning rates chosen for the ImageNet scale.
  - So the 10% comparison is confounded by feature scale, a choice the pilot never fixed. A rerun with standardised
    features would settle it; it is not pre-registered and has not been run.
- Soft-target probes are again 3.0–3.4 points below hard ones on balanced accuracy, with both feature sets.

**Reading.** The 100 draws confirm the D40 pattern with tight intervals. On frozen features, the counts-only interval
loss beats probes and HSRL's own terms by about 1.5–2.5 points, but not by the pre-registered margin. Fine-tuned
pipelines (§12.18–12.20, balanced accuracy 74–78) stay above every frozen-feature head (at most 73.6). The pilot does not show that a pathology
foundation model helps here, because of the scale confound.

---

## 13. Summary

1. **Reproduction.** On Gleason2019 (G3 vs G4/5, 10% labels), HSRL with the paper's settings is level with end-to-end
   supervised training on the same labels (Δ bal acc −0.007), with better calibration (Brier −0.011, consistent).
   With a 60-epoch Stage I (deviation) it is level on balanced accuracy with a budget-matched supervised control
   (+0.003), and modestly better on accuracy and AUROC (+0.009 each) and calibration (−0.011 Brier). The paper's large
   gains on MHIST/PCam were against semi-supervised baselines (FixMatch-type), which were not run here.
2. **Stage I collapses** under the paper's settings on 2 of 3 folds. The collapse is in scale and in dimension, with every
   hinge active throughout. With 30 epochs, escape depends on the fold. With 60 epochs HSRL original escapes on every
   fold, but always later than without term 2 (by 6–28 epochs in paired seeds), and that escape is what the 60-epoch
   gain comes from.
3. **Term 2 imposes an ordering the readers don't support** in about 63% of tuples (28% violated, 35% tie). Terms 1 and 3
   agree with linked reader agreement in about 95% of tuples. Term 2's measurable effect on training is a delayed
   escape from collapse, not better final classification.
4. **Pseudo-label errors** concentrate on split-vote patches (20% vs 4–6% error). Once core ambiguity is controlled for,
   linked violations explain nothing further. Counts-undecided tuples show a weak residual association in some
   60-epoch runs.
5. **Split-vote patches stay at about 0.63–0.67 accuracy** under every method, schedule, stage and target type tested
   (with all readers). Soft targets lower them slightly when Map1's votes are included, and leave them unchanged without
   Map1 (§8).
6. **Soft labels (Peterson-style) give the best calibration** (Brier 0.142 against 0.156–0.171 for everything else,
   15/15 pairs), but no gain in balanced accuracy. In HSRL's Stage II they cost about 1 point of balanced accuracy, by
   shifting predictions toward G4/5.
7. **The soft-target shift toward G4/5 comes from Map1** (§8). With Map1 excluded it disappears: in HSRL after Stage II,
   predicted G4/5 rate +0.049 → −0.001 and G3 recall −0.065 → +0.001. Soft targets still improve calibration, and for
   supervised training they then also improve balanced accuracy (+0.015, 14/15 pairs). Excluding Map1 also removes about
   half of the disagreement, so "Map1's bias" and "the bulk of the asymmetric disagreement" cannot be fully separated.
   Either way, how much soft labels help depends on which readers' votes they average.
8. **Pseudo-label selection must be compared at equal coverage.** At the fixed τ, soft targets and the no-Stage-I
   ablation look more precise only because they accept less of the pool. At equal coverage, escaping the Stage I
   collapse is the only change that improves precision (+2–3 points).
9. **The plan's first test is negative (exploratory pilot, §9).** On frozen features, the pairwise interval losses do
   not beat the best same-feature baseline by the pre-registered standard. Linked pathologist decisions give the same
   result as permuted ones (Δ −0.001 balanced accuracy), with any number of permutation draws, with or without Map1.
10. **The soft-label shift is Map1's specifically (§10).** Removing a different, unbiased pathologist leaves most of
    the shift in place at the same number of readers per patch.
11. **The collapse does not explain everything (§11).** On 1024 px tiles Stage I does not collapse, and HSRL is still
    level with supervised training.
12. **MHIST (§12): the full-label pipeline reproduces the paper's reference (84.5 vs 86.0 accuracy; that 86.0 is
    Path-CLIP's ResNet-50 result, §12.17), HSRL at 10% labels does not (77.6 vs 86.18).** As on Gleason, HSRL is level with supervised training on the same labels (+0.8) and better
    calibrated. The plain supervised 10% baseline, absent from the paper, beats the paper's semi-supervised baselines.
    Plain supervised training does not reach 86% even with all labels (84.5%). Soft labels again give the best
    calibration and shift soft-target HSRL toward the positive class. The exact counts-only census repeats the Gleason
    finding: term 2's ordering is proven in only about 20% of tuples and disproven in about 18%. At equal coverage,
    only Stage I improves pseudo-labels.
13. **The MHIST 10% gap is not explained by the obvious protocol differences (§12.6).** Choosing the epoch on the test
    set (+0.5 to +1.6), labelling 10% of all images (+2.3 to +2.6) and 288 px input (+0.9 to +1.5) each help a little.
    Together they would still leave HSRL about 4 points short of the paper. Under every protocol, HSRL stays within about
    1 point of supervised training.
14. **The counts-only interval loss passes its pre-registered test on MHIST (§12.7, exploratory).** On frozen features
    it beats the best baseline by +2.2 balanced and +2.4 split-vote accuracy (12–13/15 pairs, 4/5 draws). On Gleason
    the same pilot was null (§9). MHIST's counts bounds are exact; Gleason's are not. But see item 15.
15. **That gain does not survive fine-tuned features (§12.9, exploratory).** With each draw's supervised backbone, the
    interval loss is level with the best baseline on accuracy (−0.1 balanced, +0.5 split-vote). Its calibration gain
    remains (Brier better in 15/15 pairs). The worst-case variant misses the split-vote criterion by one pair (11/15).
    The frozen-feature gain looks like weak features being helped, not a general effect.
16. **A random train/test split explains about half of the MHIST level gap, not the paper's pattern (§12.10).** Three
    of four configurations rise by 3.8–4.8 points (w/o Stage I only +1.4). Supervised 100% reaches 88.3 (paper 86.0), but HSRL 10%
    reaches 82.2 (paper 86.18) and stays level with supervised 10% (81.6). HSRL beating supervised training clearly
    does not appear under any protocol we tried.
17. **The plan's joint loss differs from the pairwise worst case on real tuples (§12.11).** On MHIST 21.9% of mined
    tuples have a gap (8.1% of the loss), which meets the pre-registered bar. The LP relaxation is exact there.
18. **Inside full HSRL, the annotation-aware losses make training steadier, not more accurate (§12.12).** On MHIST,
    none of supported ordering, interval, independent worst case or joint loss passes the pre-registered test. On 5
    draws every loss, random selection included, gained only on HSRL's two weakest draws (item 19: mostly rerun
    noise). The certificate is no better than confidence filtering, and joint is no better than pairwise. On Gleason, supported ordering gains about 2 points
    by letting Stage I escape the collapse. It does so equally with shuffled votes, and ends level with supervised
    training and with a 60-epoch Stage I. Reader linkage adds nothing measurable (linked − permuted +0.6, 3/6 runs).
19. **Ten draws and a rerun control do not change item 18 (§12.13).** No D45 loss passes on 10 draws. The weak-draw
    gains are mostly regression to the mean: a plain HSRL rerun gains +1.1 on the same draws. The certified gap as a
    margin adds nothing (gap − fixed margins +0.3 on MHIST, −1.2 on Gleason). What remains is a consistent but small
    shift: every vote-informed variant lands +0.7 to +1.3 above HSRL, random selection +0.0, and only one variant (4g
    margin, 9/10) clears the bar. On MHIST these variants end about 1.5 points above supervised training with soft
    labels (exploratory). A rerun alone moves a draw's score by 1.4 points on average.
20. **No protocol we can construct reproduces the paper's MHIST table (§12.14, D48).** A random split with 10% of all
    images labelled brings HSRL to 83.8 (paper 86.18) but brings supervised 10% to 83.9 as well. Picking the epoch on
    the test set adds +0.4, and test images in the pseudo-label pool add +0.5. Only the transductive random-split
    condition gets HSRL within 2 points (84.3, by 0.1), and the ablations miss there. Stage I's gain over w/o Stage I
    is reproduced (+3.8 to +7.3, paper +5.0). Part of it may come from the ablation's unconverged Stage II classifier
    (§12.8). HSRL beating triplet-only (paper +2.8; ours −0.7 to +0.4) and matching
    full supervision (paper −0.2; ours +4.0 to +6.9 behind) appear under no protocol.
21. **The plan's losses do not beat simpler uses of the votes (§12.15, D49).**
    - Agreement weighting (+0.7 over HSRL) and the published InML loss (+0.4) end within a point of supported
      ordering (+1.0) and the interval loss (+1.2). No plan loss beats either by the rule.
    - Supported ordering does beat HSRL without term 2 (+1.3, 9/10), so its gain is not just the removal of term 2.
    - Dropping the contradicted constraints leaves pseudo-label precision unchanged (+0.2).
    - The LP relaxation changes nothing measurable and is 36% faster.
    - The supported-ordering gain grows at τ = 0.70 (+1.5, 8/10) and vanishes at 0.95 (+0.0).
22. **Choosing tuples by the votes adds nothing (§12.16, D50).**
    - With HSRL's loss, vote-sampled tuples are level with HSRL (−0.3) and below filtering (−1.4).
    - With the interval loss they reach 78.3, the best mean so far. That is +1.8 over HSRL's loss on the same
      tuples (8/10, passes), but only +0.3 over the interval loss on HSRL's own tuples.
    - So the interval loss holds up under vote sampling and HSRL's loss does not. The sampling itself does not help.
23. **The paper's MHIST baselines come from another paper (§12.17).**
    - Its supervised-100%, FixMatch, DASH, FlexMatch and Path-CLIP rows are Path-CLIP's ResNet-50 results, digit for
      digit.
    - The HSRL row's own metrics fit a test set with about 32% SSA, which is a random split; the official test set
      has 36.8%.
    - A single pathologist agrees with the other six on 78% of test images, the level our 10% models already reach.
24. **Keeping the votes in Stage III follows the votes, not the diagnosis (§12.18, D51).**
    - Pseudo-votes make HSRL track the vote share as closely as soft-label training (10/10 draws).
    - But they lose 2.5 points of balanced accuracy. Training on the whole pool, which is 29% SSA, pulls the
      predicted SSA share from 41% to 33%. Plain accuracy is unchanged.
    - The unlabelled pool adds nothing measurable.
    - With the interval Stage I the class mix stays right (77.3 balanced accuracy, best vote tracking of any HSRL
      variant).
25. **One output per pathologist gives the first measurable effect of reader identity (§12.19, D52).**
    - The model learns Map1's upgrading only with real identities (bias 1.64 against 0.40 shuffled).
    - Real beats shuffled by +0.6 balanced accuracy in 14/15 pairs.
    - The gain over soft-label training (+0.6) misses the +1.0 bar. The per-pathologist outputs are overconfident.
26. **FixMatch with our backbone beats HSRL in 10/10 draws (§12.20, D53).**
    - +3.5 balanced accuracy and +3.5 accuracy, with default settings and about 3× the compute.
    - 81.0% accuracy, the best 10% result on the official split. The paper's FixMatch row was 70.5%, from a ResNet-50.
    - The paper's main comparison does not survive a matched backbone and evaluation.
27. **Frozen-feature pilot on 100 draws (§12.21, D54, exploratory).**
    - The interval head beats the probes by 1.4–2.8 points with tight intervals, but misses the pre-registered
      margin.
    - Phikon features score below ImageNet ones at 10% labels. They tie with all labels and standardisation, so the
      gap is probably feature scale, not the features.

## 14. Possible next steps (not run)
- **New reference baseline: FixMatch (§12.20).** Any method claim on MHIST now has to beat FixMatch with the same
  backbone. (A stronger FixMatch, with EMA, cosine decay, distribution alignment and longer training, was run as a
  separate additional experiment: §15. FixMatch+ with soft labelled targets, "VoteMatch", followed as §17, and on
  the paper-like protocol as §20.) Natural next runs, each needing the go-ahead:
  - FixMatch with soft labelled targets, and with pseudo-votes instead of hard pseudo-labels: a vote-preserving
    FixMatch, which joins §12.18 and §12.20;
  - HSRL with a compute budget matched to FixMatch (for example a longer Stage III), to separate method from compute;
  - FixMatch on Gleason, folds 0–2 × 5 seeds.
- **Reader models (§12.19):**
  - use the learned per-pathologist biases to predict a de-biased consensus, without Map1's offset;
  - regularise the per-pathologist parameters, which are overconfident.
- **Frozen-feature pilot (§12.21):** rerun with standardised features before reading anything into Phikon vs ImageNet.
  It is cheap (about 40 min) but not pre-registered.
- **Class mix in Stage III (§12.18):** if the pool is used, its class mix must be handled explicitly, for example by
  reweighting pseudo-targets to the labelled prior. The labelled prior uses labelled votes only, so this stays within
  the leakage rule.
- **MHIST gap (§12.6, §12.10, §12.14):** the label curve, the single protocol checks, a random split and the combined
  search (D48) are done. No legitimate or test-set protocol reproduces the paper's table; the best one closes the level
  gap to about 2 points but not the pattern. Further protocol guessing will not settle it. What remains is to ask the
  authors (via the supervisor) for their 10% split, test set, augmentation, model-selection rule and code. Until
  then, compare against the paper with paired runs on a stated protocol: official split for the main table, A_rs as
  the closest-to-paper sensitivity check.
- **Annotation-aware Stage I losses (§12.12–12.13, §12.15, done).** All versions from the plan were tested inside full
  HSRL:
  - on 10 MHIST draws with a rerun control;
  - with the certified gap as a margin;
  - against agreement weighting and InML;
  - with the term-2, contradicted-constraint, relaxation and threshold checks;
  - with supported-order sampling (§12.16).

  None beats HSRL by the pre-registered standard beyond fixing its collapse and a shift of about one point. None beats
  the simple or published vote baselines. Options left, each needing the go-ahead:
  (a) write the result up with the census (§4, §12.4) as its motivation and the propositions (vote bounds, certificate,
  joint ≤ pairwise) as its theory; (b) 20–25 MHIST draws of HSRL, supported ordering, the extreme-vote control and
  random selection, to decide whether the one-point shift is real (about 3 h per 10 extra draws); (c) a dataset where
  linkage can matter more, for example with more readers per image. Further Stage I variants on these two datasets
  are unlikely to change the picture.
- **Gleason same-reader pilot** (cores read by the same pathologists only): less pressing after §12.9 and §12.12, since
  linkage made no difference in either the pilot or full HSRL.
- Reweight or recalibrate Map1's votes instead of removing them, to keep its coverage without its bias (§10).
- ~~Run a FixMatch-type baseline~~: done (§12.20).
- Test the term-2 mechanism hypothesis directly, e.g. by logging how far term-2 gradients oppose term-1 gradients on
  same-class pairs, or run an "escape-aware" schedule that stops Stage I a fixed number of epochs after escape.
- Split-vote patches are where all current methods stall, the annotation-aware losses included (split-vote accuracy
  0.63–0.65 on Gleason in §12.12).

---

## 15. ADDITIONAL EXPERIMENT (not part of the professor's extension plan): FixMatch+ on MHIST (D57)

> **Separate from everything above.** This section is not a test of the professor's extension plan and none of its
> numbers enter §1–§14. It tests a stronger version of the FixMatch baseline (§12.20). Its runs are in
> `results/fixmatch_plus/` and its readings in [fixmatch_plus_summary/verdict.md](fixmatch_plus_summary/verdict.md).
> It used no plan loss and changed none of the plan's files or results. Pre-registration:
> [ASSUMPTIONS.md](../ASSUMPTIONS.md) D57. Run 2026-11-27 22:48 to 2026-11-28 09:58, paused by the user 01:03–02:45;
> 30/30 runs finished.

**What was tested.** The FixMatch of §12.20 (D53) used a constant learning rate and evaluated the weights from its last
step. Three standard FixMatch / ReMixMatch settings were added one at a time, then the training length was doubled:
- `fm_ema`: evaluate a moving average of the weights (decay 0.999), as the FixMatch paper does;
- `fm_ema_cos`: + cosine learning-rate decay;
- `fm_ema_cos_da`: + distribution alignment of the pseudo-labels to the class mix of the labelled images
  (labelled votes only, within the leakage rule);
- `fm_ema_cos_da_long`: + twice the steps (3,600).

Everything else is as in D53 (backbone, data, mu = 1, threshold 0.95, batch 32, augmentations).

**Selection (validation only, official split, draws 0–4).** Rule fixed in advance: the simplest version within 0.25
points of the best mean validation balanced accuracy.

| version | mean val bal acc |
|---|---|
| FixMatch as in D53 | 79.03 |
| + EMA | 78.30 |
| + cosine | 78.69 |
| + distribution alignment | 78.99 |
| + twice the steps | **79.68** (chosen) |

**Official split, 10 draws (test set).**

| method | bal acc | SD | worst draw | acc | soft Brier | predicted SSA % |
|---|---|---|---|---|---|---|
| FixMatch+ (chosen) | 79.70 | 3.35 | 74.18 | 81.73 | 0.109 | 34.5 |
| FixMatch (D53) | 78.26 | 3.48 | 72.56 | 80.99 | 0.119 | 32.2 |
| HSRL, soft Stage II | 76.80 | 2.58 | 73.10 | 77.21 | 0.088 | 41.4 |
| Supervised, soft targets | 76.19 | 2.00 | 73.66 | 78.29 | 0.068 | 35.1 |

The official test set is 36.8% SSA.

| comparison (balanced accuracy unless stated) | draws | mean | higher | 95% CI | rule | verdict |
|---|---|---|---|---|---|---|
| **FixMatch+ − FixMatch (primary)** | 5–9 (held out) | +1.65 | 3/5 | [−1.70, +5.00] | ≥ +1.0, ≥ 4/5 | **not passed** |
| FixMatch+ − FixMatch | 0–9 | +1.43 | 7/10 | [−0.09, +2.96] | ≥ +1.0, ≥ 8/10 | not passed |
| FixMatch+ − FixMatch, accuracy | 5–9 | +1.00 | 3/5 | [−0.65, +2.65] | reported | — |
| FixMatch+ − HSRL soft | 0–9 | +2.90 | 8/10 | [+0.88, +4.92] | ≥ +1.0, ≥ 8/10 | passed |

The 10-draw view is biased upwards, because draws 0–4 helped choose the version.

**Paper-like protocol (random split, 10% of all images labelled, draws 0–4; D48 / D55).**

| method | accuracy | bal acc | SD of bal acc | worst draw (bal acc) |
|---|---|---|---|---|
| FixMatch+ (chosen) | **86.43** | 83.95 | 0.89 | 82.54 |
| FixMatch (D55) | 85.38 | 81.95 | 1.65 | 79.68 |
| HSRL (D48) | 83.77 | 80.12 | 1.07 | 79.06 |
| HSRL, soft Stage II (D55) | 83.69 | 81.19 | 1.16 | 79.98 |

| comparison | metric | mean | higher | 95% CI | verdict (≥ +1.0, ≥ 4/5) |
|---|---|---|---|---|---|
| FixMatch+ − FixMatch | accuracy | +1.04 | 5/5 | [−0.07, +2.16] | passed |
| FixMatch+ − FixMatch | bal acc | +2.00 | 5/5 | [+0.79, +3.21] | passed |
| FixMatch+ − HSRL | accuracy | +2.66 | 5/5 | [+1.03, +4.29] | passed |

**Reading.**
- **Against HSRL:** FixMatch+ clearly beats HSRL on both protocols: +2.9 balanced accuracy on the official split
  (8/10), +2.7 accuracy on the paper-like protocol (5/5).
- **Against plain FixMatch:** it is about 1–2 points better on average, and better on all 5 paper-like draws. But the
  primary pre-registered test on held-out draws did not pass (3/5 draws), so the gain is not established.
- **Against the paper:** paper-like accuracy is 86.43% against the paper's 86.18%. That is level, not a clear win:
  2 of 5 draws are above 86.18 (range 85.57–87.51), and the paper's test set is not ours.
- **Which settings helped:** the averaged weights alone did not help on validation (−0.7). The gain came with the full
  combination and the longer training. Distribution alignment moved the predicted SSA share from 32.2% to 34.5%
  (test set 36.8%) and improved the soft Brier score (0.119 → 0.109). Both are still worse than soft-label HSRL and
  supervised training (0.088 / 0.068).
- **Cost:** about 23 min per run against about 11 min for D53's FixMatch.
- **Votes:** none of this uses the reader votes beyond the labelled images' class mix. It is a stronger baseline, not
  a vote-aware method.

**How this is kept separate from the professor's plan and from future runs of the authors' code.**
- Code: only `hsrl/fixmatch.py` (method `fixmatch`, options off by default), `configs/fixmatch_plus_mhist.yaml`,
  `analysis/fixmatch_plus_check.py`, the `fixmatch_plus` parts of `scripts/run_queue.py` and
  `tests/test_fixmatch_plus_d57.py`. The HSRL stages (`hsrl/stages.py`), the plan's losses (`hsrl/losses.py`) and their
  configs were not changed by this experiment.
- Results: only `results/fixmatch_plus/` and `results/fixmatch_plus_summary/`. No plan summary reads them.
- Documents: reported only in this section, the D57 entry of ASSUMPTIONS.md, and pages or slides headed
  "Additional experiment".
- When the authors' HSRL code arrives, the professor's plan is run on it in its own folder and results root (see
  the separation rule). Those results are compared with the authors' HSRL, not with FixMatch+.

---

## 16. ADDITIONAL ANALYSIS (no training; not part of the professor's plan): what the trained models give for free (D58)

> **Separate from the professor's plan** (SEPARATION RULE). Pre-registered in [ASSUMPTIONS.md](../ASSUMPTIONS.md) D58;
> tables in [posthoc_summary/verdict.md](posthoc_summary/verdict.md). Run 2026-12-07. The 75 saved MHIST models (official
> split: 6 methods × 10 draws; paper-like protocol: 3 methods × 5 draws) were re-scored. The plain view reproduces every
> saved prediction within 0.0015.

**No free gain for FixMatch+.** All pre-registered readings fail (PASS = mean ≥ +1.0 and ≥ 8/10, or ≥ 4/5):

| FixMatch+ | change in balanced accuracy | draws higher |
|---|---|---|
| test-time augmentation (8 rotations and flips) | +0.08 | 6/10 |
| decision threshold chosen on validation | −0.49 | 6/10 |
| both | −0.03 | 6/10 |
| ensemble with FixMatch and HSRL soft (same labels) | +0.29 | 6/10 |
| paper-like protocol, TTA (accuracy) | +0.20 | 2/5 |

On the paper-like protocol FixMatch+ with TTA averages 86.63% accuracy (draws 85.67–88.02, 3/5 above 86.18). This is
descriptive only, and TTA did not pass its own test there.

**TTA helps the weaker models (descriptive, not pre-registered):** +1.6 balanced accuracy for HSRL soft, +1.9 for
supervised soft, +1.0 for HSRL, +0.9 for the interval loss (means of 10 draws). FixMatch-type training already makes
the model insensitive to rotations and flips, because its strong augmentation includes them.

**Where the models fail (D1).** Accuracy against the majority and mean confidence, by how the 7 pathologists split:

| method | right on 4–3 | confident on 4–3 | right on 7–0 | confident on 7–0 |
|---|---|---|---|---|
| FixMatch+ | 61.0% | 91.8% | 90.5% | 96.5% |
| FixMatch | 61.0% | 93.0% | 89.4% | 96.8% |
| HSRL soft | 56.4% | 78.5% | 87.8% | 85.7% |
| supervised, soft targets | 56.5% | 66.4% | 87.6% | 78.7% |

On images the pathologists themselves split 4–3 (57% agreement), FixMatch+ is right 61% of the time but 92% sure.
Its confidence hardly depends on how much the experts agree (92% → 97%).

**A free fix for that (D2).** A single temperature fitted on the validation labels cuts FixMatch+'s soft Brier
against the vote share from 0.109 to 0.064 (T = 4.1). That is below soft-label supervised training (0.068), and it
needs no training. VoteMatch (D59) is therefore also judged against temperature-scaled FixMatch+ (reading H2T).

---

## 17. ADDITIONAL EXPERIMENT (not part of the professor's plan): VoteMatch on MHIST (D59)

> **Separate from the professor's plan** (SEPARATION RULE). Pre-registered in [ASSUMPTIONS.md](../ASSUMPTIONS.md) D59,
> including reading H2T, which was added after D58 and before any VoteMatch result. Tables in
> [votematch_summary/verdict.md](votematch_summary/verdict.md) and [votematch_summary/per_draw.csv](votematch_summary/per_draw.csv).
> Run 2026-12-07 04:06–14:43; 20/20 runs, official split, draws 0–9, paired with D57's FixMatch+ on the same draws
> and seeds. The summary matches every run's own `metrics.json` within 0.005 points.

**What was tested.** Two versions of FixMatch+, fixed in advance with no tuning:
- `vm_soft`: the labelled images are trained towards their vote share q instead of the majority label (labelled votes
  only).
- `vm_full`: vm_soft plus an "unsure-image" term: unlabelled images below the confidence threshold, which FixMatch
  ignores, add KL(p_weak ‖ p_strong). No vote of an unlabelled image is used.

**Methods** (official split, mean of 10 draws; final EMA models):

| method | bal acc | SD | worst | acc | soft Brier | soft Brier, val. temperature | right on 4–3 | confident on 4–3 | predicted SSA |
|---|---|---|---|---|---|---|---|---|---|
| VoteMatch, soft targets only (vm_soft) | **81.5** | 3.3 | 75.9 | **83.5** | 0.064 | **0.058** | 61.5% | 74.9% | 34.2% |
| VoteMatch, + unsure-image term (vm_full) | 76.9 | 3.8 | 72.2 | 80.6 | **0.063** | 0.066 | 61.7% | 65.7% | 29.0% |
| FixMatch+ (D57) | 79.7 | 3.4 | 74.2 | 81.7 | 0.109 | 0.064 | 61.0% | 91.8% | 34.5% |
| FixMatch (D53) | 78.3 | 3.5 | 72.6 | 81.0 | 0.119 | 0.069 | 61.0% | 93.0% | 32.2% |
| HSRL, soft Stage II | 76.8 | 2.6 | 73.1 | 77.2 | 0.088 | 0.082 | 56.4% | 78.5% | 41.4% |
| supervised, soft targets | 76.2 | 2.0 | 73.7 | 78.3 | 0.068 | 0.077 | 56.5% | 66.4% | 35.1% |

**Pre-registered readings** (against FixMatch+, paired over 10 draws):

| reading | vm_full (primary) | vm_soft (secondary) |
|---|---|---|
| H1 balanced accuracy ≥ −0.5 | **no**: −2.76 (3/10) | PASS: +1.79 (7/10), 95% CI [−0.80, +4.38] |
| H2 soft Brier ≤ −0.010, lower in ≥ 8/10 | PASS: −0.046 (10/10) | PASS: −0.045 (10/10) |
| H2T the same after a validation temperature on both | no: +0.001 (5/10) | no: −0.006 (8/10) |
| H3 balanced accuracy ≥ +1.0, higher in ≥ 8/10 | no | **no**: +1.79 but 7/10 |

**Primary finding: does not hold.** The pre-registered main version, vm_full, loses 2.8 points of balanced accuracy
against FixMatch+.

**Reading.**
- **The unsure-image term hurts.** Against vm_soft it costs 4.55 points of balanced accuracy (2/10 draws higher). It
  lowers the predicted SSA share from 34.2% to 29.0% and SSA recall from 74.0% to 63.1% (HP recall 89.0% → 90.8%).
  Its exact cause is untested.
- **Soft targets are the promising part.** vm_soft has the highest balanced accuracy of any 10%-label method on the
  official split in this project: 81.5, against 79.7 for FixMatch+ (+1.8, 7/10) and 76.8 for HSRL soft (+4.7, 9/10,
  not pre-registered). Accuracy is higher than FixMatch+ in 8/10 draws (83.5 against 81.7). By the pre-registered
  rule (8/10 draws), the gain is not established.
- **Confidence follows the votes, but mostly as a temperature would.** vm_soft halves the soft Brier against the
  vote share (0.064 against 0.109, 10/10 draws). On 4–3 images it is 75% confident instead of 92%. After a
  validation temperature on both models the difference shrinks to −0.006, short of the −0.010 bar (H2T).
- **Not established and not claimed:** that VoteMatch beats FixMatch+, or that it follows the votes better than
  temperature-scaled FixMatch+. A rerun on further draws, or on the authors' split, would settle the accuracy gain.

**Separation.** Code: `hsrl/fixmatch.py` (option `uncertain_weight`, off by default), `configs/votematch_mhist.yaml`,
`analysis/votematch_check.py`, the `votematch` parts of `scripts/run_queue.py`, `tests/test_votematch_d59.py`.
Results only in `results/votematch/` and `results/votematch_summary/`; no plan summary reads them. Reported only
here, in ASSUMPTIONS D59 and on pages or slides headed "Additional experiment".

---

## 18. Post-hoc views of the professor's plan (D60 part A; no training, plan runs only)

> Chosen on 2026-12-11, after every result was known, for the final presentation: descriptive, not pre-registered. The
> verdicts of §12.12–12.16 and the D55 / D56 summaries stay the verdicts. Tables in
> [plan_forest_summary/report.md](plan_forest_summary/report.md); recorded in [ASSUMPTIONS.md](../ASSUMPTIONS.md) D60.
> No FixMatch, FixMatch+ or VoteMatch file is read. p = two-sided exact sign test over paired draws or runs (ties
> dropped); 95% intervals are paired t-intervals and optimistic (one MHIST test set; three Gleason test-slide sets).

**The plan's gain in every setting.** Balanced accuracy, plan loss minus HSRL with soft Stage II (the plan's matched
baseline, only Stage I differs):

| setting | supported ordering | interval loss |
|---|---|---|
| MHIST, official split (10 draws) | +1.02 [−0.23, +2.27], 7/10, p = 0.34 | +1.16 [−0.27, +2.59], 6/10, p = 0.75 |
| MHIST, paper-like protocol (5 draws) | +0.37 [−2.39, +3.13], 3/5, p = 1.00 | +0.70 [−0.74, +2.14], 3/5, p = 1.00 |
| Gleason2019 (15 runs) | +1.48 [+0.34, +2.62], 11/15, p = 0.12 | +1.04 [−0.51, +2.60], 10/15, p = 0.30 |

All six estimates are positive; only one interval excludes zero, and no single comparison reaches p < 0.05. Against
HSRL with the paper's settings (hard Stage II targets) the picture splits by dataset: on MHIST +3.09 and +3.23 (both
10/10, p = 0.002); on Gleason +0.38 and −0.06, because the soft Stage II the plan prescribes costs about a point on
Gleason (§6).

**Sign tests next to the pass rule.** The pass rule (mean ≥ +1.0 and higher in ≥ 8/10, 12/15 or 4/5) is about size
and consistency; the sign test asks how surprising the count of wins would be if the methods were equal. With 5 draws
the smallest possible p is 0.0625.

| comparison | where | Δ | higher | p | pass rule |
|---|---|---|---|---|---|
| supported (counts only) − HSRL soft | Gleason, 15 runs | +2.02 | 12/15 | 0.035 | PASS (D55) |
| interval − HSRL, paper settings | paper-like, 5 draws | +1.77 | 5/5 | 0.062 | PASS (D55) |
| supported − HSRL, paper settings | paper-like, 5 draws | +1.44 | 4/5 | 0.375 | PASS (D55) |
| supported − supervised soft | MHIST official, 10 draws | +1.62 | 9/10 | 0.021 | descriptive |
| pseudo-label precision at 70% coverage, supported − HSRL soft | Gleason, 15 runs | +2.47 | 13/15 | 0.007 | descriptive |
| the same, interval − HSRL soft | Gleason, 15 runs | +2.66 | 12/15 | 0.035 | descriptive |
| coverage at 90% precision, supported − HSRL soft | MHIST official, 10 draws | +3.39 | 8/10 | 0.109 | descriptive |

**Agreement with a pathologist panel (MHIST official split).** Each model is compared with the majority of six of the
seven pathologists, averaged over which one is left out; a 3–3 tie counts half. The left-out pathologist, scored the
same way, agrees on 78.1% (§12.17). HSRL 76.7, HSRL soft 76.6, supported 77.8, interval 78.2, supervised soft 77.7.
Interval − HSRL: +1.47 (7/10, p = 0.34), within rerun noise (§12.13). So the plan brings HSRL to about the level of a
single pathologist, without a significant gain.

**Collapse in one run.** Gleason fold 0 seed 0, feature spread on validation images relative to before training:
HSRL drops below 0.1 at epoch 6, bottoms out at 0.04 and recovers only at epochs 28–29 (0.12, 0.39); supported
ordering collapses too (below 0.1 at epochs 7–16, lowest 0.07) and escapes at epoch 19 (1.23); the interval loss stays
at 2.2–2.5 from the first epoch on. Values in
[plan_forest_summary/collapse_f0s0.csv](plan_forest_summary/collapse_f0s0.csv).

**Formal results, re-checked 2026-12-11** (`analysis/proof_checks.py`): vote bounds (up to 7 pathologists), the
certificate's soundness and completeness and joint ≤ pairwise (up to 5): 0 violations. Joint < pairwise never occurs
with at most two split-vote images (0 of 3,312 cases) and occurs in 1,652 of 3,462 cases with three or four.

---

## 19. ADDITIONAL ANALYSIS (not part of the professor's plan): flagging disputed images and agreement with a pathologist panel (D60 part B)

> **Separate from the professor's plan** (SEPARATION RULE). No training. Chosen on 2026-12-11 after the D59 results
> were known: exploratory, not pre-registered. MHIST official split, draws 0–9, final models; test votes only score.
> Tables in [flagging_summary/report.md](flagging_summary/report.md); recorded in ASSUMPTIONS D60.

**Which images does a model doubt?** Rank the test images by the model's confidence and ask how well low confidence
picks out the images the pathologists split 4–3 (AUROC; 0.5 = chance). A temperature cannot change this ranking
(checked: largest change 1.9e-5 under T = 2, 4, 8), so this is something D58's free temperature fix does not give.

| method | flags 4–3 images | flags any disputed image | agrees with the other six | confidence on 4–3 |
|---|---|---|---|---|
| VoteMatch, soft targets | **0.704** | **0.686** | **82.4** | 74.9% |
| VoteMatch, + unsure-image term | 0.684 | 0.664 | 79.5 | 65.7% |
| FixMatch+ | 0.646 | 0.621 | 80.7 | 91.8% |
| FixMatch | 0.639 | 0.617 | 79.9 | 93.0% |
| HSRL, soft Stage II | 0.602 | 0.604 | 76.6 | 78.5% |
| supervised, soft targets | 0.673 | 0.654 | 77.7 | 66.4% |
| a single pathologist | | | 78.1 | |

VoteMatch (vm_soft) − FixMatch+: 4–3 flag AUROC +0.058 (10/10, p = 0.002), any disputed image +0.065 (9/10,
p = 0.021), panel agreement +1.7 (8/10, p = 0.11, not established).

**Reading.**
- Training on vote shares changes which images the model doubts, not only how sure it is overall. Soft-label
  supervised training shows the same direction (any disputed image 0.654 vs FixMatch+ 0.621, 9/10), so the gain comes
  with the vote-share targets rather than with VoteMatch alone.
- With 10% of the labels, FixMatch, FixMatch+ and VoteMatch agree with a panel of pathologists more often than a single
  pathologist does (79.9, 80.7, 82.4 vs 78.1). This is agreement with the majority of the pathologists, not with a
  true diagnosis.
- Example images for the slides (draw 0, typical by a fixed rule): MHIST_alr (7–0 HP), MHIST_cbg (7–0 SSA), MHIST_cus
  (4–3; FixMatch+ 99% sure, VoteMatch 79%).

**Separation.** Code `analysis/flagging_check.py`; results only in `results/flagging_summary/`; no plan summary reads
them. Reported only here, in ASSUMPTIONS D60 and on slides headed "Additional experiment".

---

## 20. ADDITIONAL EXPERIMENT (not part of the professor's plan): VoteMatch on the paper-like protocol (D61)

> **Separate from the professor's plan** (SEPARATION RULE). Pre-registered in [ASSUMPTIONS.md](../ASSUMPTIONS.md) D61
> before any run. Tables in [votematch_paperlike_summary/verdict.md](votematch_paperlike_summary/verdict.md) and
> [votematch_paperlike_summary/per_draw.csv](votematch_paperlike_summary/per_draw.csv). Run 2026-12-12 01:01–03:05; 5/5 runs, each
> the full 3,600 steps. The summary matches every run's own `metrics.json` exactly.

**What was tested.** §17's vm_soft (FixMatch+ trained towards the labelled images' vote shares) on the paper-like
protocol of §15: random split, 10% of all images labelled (315 labelled, 1,642 unlabelled, 977 test), draws 0–4.
Paired with §15's paper-like FixMatch+ on the same draws and seeds; only the labelled targets differ.

| method (paper-like protocol, 5 draws) | accuracy | SD | range | bal acc | soft Brier | confident on 4–3 | flags 4–3 (AUROC) |
|---|---|---|---|---|---|---|---|
| VoteMatch, soft targets (D61) | 85.9 | 1.3 | 84.6–87.9 | 82.9 | **0.054** | 74.8% | **0.749** |
| FixMatch+ (D57) | **86.4** | 0.9 | 85.6–87.5 | **83.9** | 0.087 | 93.3% | 0.689 |
| FixMatch (D55) | 85.4 | 1.0 | 84.2–87.0 | 81.9 | 0.094 | 94.3% | 0.676 |
| HSRL, paper settings (D48) | 83.8 | 2.0 | 81.0–86.4 | 80.1 | 0.083 | 88.1% | 0.663 |
| the paper's HSRL (its own test set) | 86.18 | | | | | | |

**Pre-registered readings** (VoteMatch − FixMatch+, paired over 5 draws):
- V1 (primary) accuracy: −0.51 [−1.52, +0.49], higher in 1/5 (one tie), p = 0.63: **no**.
- V2 balanced accuracy: −1.06 [−3.48, +1.36], 2/5, p = 1.00: no.
- V3 the paper's 86.18% (descriptive): **level with it**, 85.92% (2/5 draws above).

**Reading.**
- **The accuracy gain from the official split does not carry over.** On the official split vm_soft was +1.7 accuracy
  and +1.8 balanced accuracy above FixMatch+ (§17); here it is −0.5 and −1.1. Neither result is established (10 and
  5 draws). Taken together, soft targets do not change accuracy reliably; FixMatch+ remains the most accurate method
  on this protocol.
- **What carries over is how the model doubts.** As on the official split: the soft Brier against the vote share is
  lower in 5/5 draws (−0.034), confidence on 4–3 images falls from 93% to 75% (5/5), and low confidence picks out the
  4–3 images better (AUROC +0.060, 5/5). With 5 draws, the smallest possible p is 0.0625.
- Against HSRL with the paper's settings on the same draws: +2.15 accuracy, 5/5 draws.
- **Not established and not claimed:** that VoteMatch is more accurate than FixMatch+, or that it beats the paper's
  86.18% (a different test set).

**Separation.** Code: the `votematch_paperlike` parts of `scripts/run_queue.py`, `analysis/votematch_paperlike_check.py`,
`scripts/chain_d61_d62.py`, `tests/test_votematch_paperlike_robustness_d61_d62.py`. Results only in `results/votematch/*_vm_soft_rs` and
`results/votematch_paperlike_summary/`; no plan summary reads them. Reported only here, in ASSUMPTIONS D61 and on slides
headed "Additional experiment".

---

## 21. ADDITIONAL ANALYSIS (no training; not part of the professor's plan): robustness to synthetic image shifts (D62)

> **Separate from the professor's plan** (SEPARATION RULE). Pre-registered in [ASSUMPTIONS.md](../ASSUMPTIONS.md) D62
> before any model was run. Tables in [robustness_summary/verdict.md](robustness_summary/verdict.md),
> [per_condition.csv](robustness_summary/per_condition.csv) and [per_draw.csv](robustness_summary/per_draw.csv).
> Run 2026-12-12 03:06–03:19 (80 saved models × 10 conditions × 977 test images). **The shifts are synthetic changes of
> the MHIST test images, not images from another hospital or scanner.**

**Question.** Peterson et al. (2019) report that training on the human vote distribution makes models more robust
under distribution shift. Does it hold for the vote-trained models here?

**Set-up.** Each of the 80 official-split models (8 methods × draws 0–9) predicts on the clean test set and on 9
shifted copies: stain changes (HED deconvolution), colour changes (brightness, contrast, saturation, hue) and
Gaussian blur (σ = 0.5 / 1 / 2 px), three levels each. The clean condition reproduces the saved results: largest
balanced-accuracy change for one model 0.55 points, mean change below 0.11 for every method (bf16 rounding; at most 5
of 977 predictions change per model).

| method (10 draws) | clean bal acc | shifted bal acc | drop | clean NLL | shifted NLL | confident under shift |
|---|---|---|---|---|---|---|
| VoteMatch, soft targets | **81.5** | **76.7** | 4.8 | **0.42** | 0.50 | 86% |
| VoteMatch, + unsure-image term | 76.9 | 72.5 | 4.4 | 0.45 | **0.48** | 75% |
| FixMatch+ | 79.7 | 74.9 | 4.7 | 0.74 | 0.86 | 95% |
| FixMatch | 78.3 | 73.3 | 4.9 | 0.86 | 0.99 | 95% |
| supervised, soft targets | 76.3 | 70.3 | 6.0 | 0.47 | 0.51 | 74% |
| supervised, hard targets | 75.0 | 69.4 | 5.6 | 0.72 | 0.80 | 91% |
| HSRL, soft Stage II | 76.8 | 70.4 | 6.4 | 0.54 | 0.57 | 81% |
| HSRL | 74.7 | 68.2 | 6.5 | 0.59 | 0.68 | 89% |

By family (drop in balanced accuracy, VoteMatch soft / FixMatch+): stain 0.5 / 0.2, colour 1.3 / 0.9, blur 12.6 / 13.1.
Stain and colour changes cost every method little (at most 4.5 points); the two stronger blur levels cost all of them
14–26 points.

**Pre-registered readings** (paired over 10 draws; shifted = mean of the 9 shifted conditions):

| pair | R1 smaller drop | R2 shifted bal acc | R3 shifted NLL |
|---|---|---|---|
| VoteMatch soft − FixMatch+ (primary) | no: +0.05 (5/10) | no: +1.79 (6/10) | **PASS**: −0.36 (10/10, p = 0.002) |
| supervised soft − hard | no: +0.43 | no: +0.85 | **PASS**: −0.29 (10/10, p = 0.002) |
| HSRL soft − hard | no: −0.06 | **PASS**: +2.19 (10/10, p = 0.002) | **PASS**: −0.11 (9/10, p = 0.021) |

**Verdict by the pre-registered rule: supported on these synthetic shifts**, through R3 (lower NLL in the primary pair
and in both secondary pairs).

**Reading.**
- **Vote-trained models are not more robust in accuracy.** They lose as much balanced accuracy under the shifts as the
  same method with hard targets (R1: no in all three pairs). Where they are ahead under shift, they were already ahead
  on clean images.
- **The NLL advantage is mostly better calibration, kept under shift.** VoteMatch − FixMatch+ NLL is −0.32 on clean
  images and −0.36 under shift; supervised soft − hard −0.25 and −0.29; HSRL soft − hard −0.04 and −0.11. The gap
  widens a little under shift in every pair, so soft targets keep their calibration advantage when the images change,
  but most of it is present before any shift.
- **No model signals the heavy blur.** At σ = 2 px every model falls to 50–57 balanced accuracy, yet confidence does
  not fall: FixMatch+ is 96% confident at 66% accuracy, VoteMatch 89% at 68%, soft-target supervised 77% at 64%. Soft
  targets lower the overconfidence but do not remove it.
- In Peterson's terms: confirmed for calibration (NLL) on these shifts, not for accuracy. A test on images from a
  second hospital would be needed for the clinical claim.

**Separation.** Code: `analysis/robustness_check.py`, `scripts/chain_d61_d62.py`, `tests/test_votematch_paperlike_robustness_d61_d62.py`.
Predictions only in `results/robustness/` (gitignored: it holds a cache of corrupted MHIST images); readings in
`results/robustness_summary/`. No plan summary reads them. Reported only here, in ASSUMPTIONS D62 and on slides headed
"Additional analysis".
