# ASSUMPTIONS.md

Every choice that the HSRL paper (ACCV 2026 #936) or the task does not fix, with a justification.
Items marked **[pending]** wait for the user's confirmation.

## Data (Phase 0)
- **A0.1 Data location.** Raw data is `data/gleason/` (not `data/gleason2019/`). Training images extracted to
  `data/gleason/TrainImgs/`; map k extracted to `data/gleason/Map{k}/`. *Why:* the actual folder layout found on disk.
- **A0.2 core_id = `slide{SSS}_core{CCC}`, group = slide.** Taken from the file names. Patient IDs are not released.
  *Why:* slide is the only grouping recoverable from the data.
- **A0.3 Orphan masks excluded.** `slide007_core137` and `slide007_core145` (Maps 1–5) and `slide006_core137` (Map4)
  have no image and are ignored. *Why:* there is no image to tile, and overlap tests could not match the Map4 orphan to any core.
  The remaining 1171 maps match the count in Foucart et al. (2021).
- **A0.4 Map folder k = pathologist k** on every image. *Why:* stable per-folder signatures across all 6 slides
  (Phase 0 report §5). This is not provable from the files.
- **A0.5 Label semantics.** Resolved by user decisions D1 and D2 below.
- **A0.6 All-zero masks.** Resolved by user decision D3 below.

## Patch dataset (Phase 1): user decisions (2026-10-20)
- **D1 Value 0 = unannotated (no opinion), not benign.** A reader's patch label is their dominant class over the
  patch's tissue pixels, with 0 counted as its own class. The label is valid only if that class covers >= 60%
  (`min_coverage`) and is not 0. Otherwise the reader gives no label ("none").
- **D2 Value 6 = benign**, merged with value 1.
- **D3 Entirely-zero masks = reader did not annotate that core.** The 20 masks are excluded, and coverage is recomputed:
  cores per reader r1 241, r2 139, r3 232, r4 238, r5 237, r6 64; readers per core: >=3 243, >=4 232, >=5 152, 6 36.
  One core (slide005_core102: Maps 3 and 5 empty) is left with 2 readers, so it yields no kept patches.
- **D4 Binary task: G3 -> 0, G4 or G5 -> 1.** Benign readers are handled by `benign_rule`: `ignore` (reader -> NA, default
  for now) or `drop` (drop the patch). Both are reported; the final choice is pending.
- **D5 Splits: 3 folds grouped by slide, each with 2 test slides.** There is no core-level split, because patient IDs
  are unavailable. Validation comes from training slides. The 10% labelled subset comes from training slides only,
  stratified, with a fixed seed.
- **D6 Both 512 px and 1024 px tiles** are built (each resized to 224x224). No choice has been made yet.
- **D7 Map2 kept.** Any reader can be excluded with `exclude_readers` (e.g. `exclude_readers=[2]`).
- **D8 Agreement statistics use tissue pixels only, with value 0 excluded.**

## Patch dataset (Phase 1): implementation choices
- **A1.1 Tissue mask.** HSV saturation > Otsu threshold, computed per core on an 8x-downsampled saturation image.
  No morphology. Thresholds range 58–83 (median 69). *Why:* the task asks for a simple Otsu/saturation mask.
  Visual check: lumens and glass are excluded, stroma and epithelium kept.
- **A1.2 Tiling grid.** Non-overlapping tiles on a grid centred in the image. Incomplete edge tiles are dropped.
  Image sides are multiples of 512, so 512 px tiling is exact. For 1024 px, a 4608 or 5632 px side leaves a
  256 px margin on each side, which is glass. Tiles with < 50% tissue are skipped.
- **A1.3 Patch images.** Crops are resized to 224x224 with LANCZOS and saved as lossless PNG. *Why:* avoids a second
  round of JPEG compression.
  Every tissue tile is saved, not only kept patches, so labelling rules can change without re-tiling.
- **A1.4 Coverage denominator = all tissue pixels in the patch**, including unannotated ones (follows D1).
- **A1.5 Column meanings.** `n_readers` = number of valid binary votes. `n_annotators` = readers who annotated the core
  and are not excluded. `q = votes_g4 / n_readers`. `tie` means votes_g4 = n_readers / 2. A tie has no
  `majority_label`. `raw_r{k}` and `cov_r{k}` keep each reader's raw label and coverage for later
  vote-handling modes (linked / permuted / counts_only).
- **A1.6 Fold pairing.** Test pairs {001,003}, {002,005}, {006,007}. Chosen out of all 15 partitions by minimising
  sum|test share - 1/3| + sum|test G4 rate - overall|. The same partition ranks first for all four tile/rule
  combinations, so the pairing is fixed in the config.
- **A1.7 Validation split.** About 15% of training-slide patches, grouped by core (StratifiedGroupKFold, 7 splits,
  first split, stratified by majority label with ties as a third stratum). Val cores may share a patient with
  train cores because patient IDs are unknown. This affects only model selection.
- **A1.8 Labelled subset.** Round(10%) of each stratum (G3 / G4 / tie) of the train split, using rng([seed, fold]),
  seed 0. Tie patches can be drawn as labelled but are excluded from majority-label training (`train_majority = 0`),
  so the unlabelled pool stays independent of ties. The labelled subset stays fixed across model seeds.
  Stratifying uses the majority labels of all train patches, including ones that end up unlabelled. This is a
  dataset-construction step requested in the task; it never enters a loss.
- **A1.9 Leakage-safe file layout.** `train_unlabelled.csv`, `val.csv` and `test.csv` carry only ids and paths. Votes exist
  only in `patches.csv` (analysis and evaluation) and `labelled_list.csv` (training).
- **A1.10 Unlabelled pool definition [pending].** By default the unlabelled pool is the kept patches: those with >= 3 valid
  G3/G4-5 votes. That filter uses votes on unlabelled patches to decide which images enter Stage III, which
  arguably is a sampling decision covered by the leakage rule. An alternative pool, "all tissue tiles on train
  cores", needs no votes (fold0: 6406 vs 4622 tiles at 512 px). It is reported but not yet used.

## Phase 1 approval: user decisions (2026-10-20)
- **D9 Main setting = p512 tiles.** p1024 is kept only for a later sensitivity check.
- **D10 Label set = `labels_benign-drop`.** A patch is dropped if any reader's valid label is benign.
- **D11 Stage III unlabelled pool = the vote-filtered `train_unlabelled` split**, the same for every method. This defines
  the task as *grading cancer patches* (G3 vs G4/5). Selecting the pool uses annotation information: patches enter
  only if >= 3 readers gave a valid G3/G4/5 label. That information never enters a loss, but it does decide which
  images Stage III may pseudo-label. The vote-free pool ("all tissue tiles on training cores") remains as a
  robustness option: `data.unlabelled_pool=all_tissue`.
- **D12 Reader exclusion.** `data.exclude_readers` in the training config selects a label set built with that reader
  removed. Built: `excl-r1`, `excl-r2`, `excl-r1-r2` (p512, benign-drop). Excluding a reader changes which patches
  are kept and their majority labels, so exclusion happens when the label set is built, not at training time.
  Kept patches: all readers 8,897; no r1 7,212 (82% unanimous); no r2 8,806; no r1+r2 6,940.
  The fold pairing stays fixed across these sets.

## HSRL implementation (Phase 2)
Values fixed by the paper/task: EfficientNet-B2 (ImageNet), 128-d L2-normalised projection, squared Euclidean distance,
Eq. 5 with alpha=1.0, beta=0.5, gamma=0.5; Stage I AdamW lr 1e-4, wd 1e-4, 30 epochs; Stage II lr 1e-3, 5 epochs;
Stage III tau=0.85, 10 epochs, lr 1e-5; flips, 180-degree rotation, colour jitter; 224x224 input.
- **A2.1 Backbone.** timm `efficientnet_b2` (default pretrained tag `ra_in1k`), `num_classes=0`, global average pooling,
  1408-d features, `drop_rate=0`, `drop_path_rate=0`. *Why:* the paper gives no dropout; this keeps the backbone deterministic.
- **A2.2 Projection head g.** Linear(1408, 1408) -> ReLU -> Linear(1408, 128) -> L2-normalise. *Why:* the hidden width is unspecified.
  With width 1408, f is 7.70M params and f+g is 9.86M, matching the paper's Table 3 (baseline 7.7M, HSRL 9.9M).
- **A2.3 Classifier h.** Linear(1408, 2) on backbone features; softmax in the loss and at prediction.
- **A2.4 Augmentation.** H-flip p=0.5, V-flip p=0.5, rotation by exactly 180 degrees with p=0.5 (the paper's
  "180° rotations", read literally; note that H+V flip together already equal a 180-degree rotation), and ColorJitter(brightness 0.2,
  contrast 0.2, saturation 0.2, hue 0.05). The jitter strengths are unspecified. ImageNet mean/std normalisation. Applied
  in every training stage, including Stage II, since the paper says "during training". No augmentation at prediction.
  Alternatives available: `augment.rotation=rot90|none`.
- **A2.5 Tuple mining (not in the paper; task default).** Class-balanced batches of 32 (16 per class). Every sample in
  the batch is an anchor. p = random same-class sample; n = nearest different-class sample; c = second-nearest
  different-class sample (`conf_rule=second_nearest`). Option (ii) `boundary` picks the different-class sample, other than n,
  with the smallest |d(x, own centroid) - d(x, nearest other centroid)|. Centroids are means of the
  normalised batch embeddings, not renormalised. Mining uses detached embeddings; the loss uses the same forward pass's
  embeddings with gradient. In a binary task n and c always share a class.
- **A2.6 Loss reduction.** Mean over all anchors in the batch. The hinge terms are summed unweighted, as in Eq. 5.
  `stage1.terms=[1,3]` drops the beta term.
- **A2.7 Class-balanced sampler.** Each class is drawn without replacement from a reshuffled permutation, refilled when
  exhausted, so the minority class (G3) is cycled more often. One epoch = ceil(N_labelled / 32) batches.
- **A2.8 Batch size 32 in all stages.** The paper does not give one. Fits easily in 8 GB with bf16 autocast (see smoke-test memory).
- **A2.9 Optimisers.** AdamW with wd 1e-4 in all stages. The paper names AdamW only for Stage I. Constant learning rate,
  no warm-up or schedule (none given).
- **A2.10 Stage II.** f and g are frozen and f runs in eval mode, so BatchNorm statistics are not updated ("frozen").
  Labelled loader shuffled (not class-balanced). Targets: `hard` (one-hot majority) or `soft` (1-q, q).
- **A2.11 Stage III.** One prediction pass over the unlabelled pool (no augmentation, eval mode); accept max prob > tau
  with hard argmax pseudo-labels. Then train f, g, h on labelled + accepted data with CE, shuffled, model in train mode.
  g gets no gradient, since only CE is used. Labelled targets are hard by default (`stage3.labelled_targets`). With
  `refresh_every_epoch=true`, pseudo-labels are re-predicted before each epoch.
- **A2.12 Model selection.** No early stopping or checkpoint selection: the model after the last epoch of each stage is
  used, since the paper describes none. Val predictions are saved for reporting only.
- **A2.13 Mixed precision.** bf16 autocast for the backbone; embeddings, distances, logits and losses in fp32; no grad scaler.
- **A2.14 Tuple logging.** Every Stage I tuple → `tuples_stage1.csv`: epoch, global step, the four patch_ids,
  d_ap / d_an / d_nc / d_ac (computed in the forward pass before that step's update), the three hinge values, and
  `t{k}_active` = hinge > 0. All three hinges are logged even when a term is excluded from the loss.
- **A2.15 Supervised-only baseline.** f + h trained end-to-end with CE on the labelled set. The schedule (35 epochs = the
  Stage I + II epoch budget, lr 1e-4) is provisional until Phase 3.
- **A2.16 Determinism.** Seeds for python/numpy/torch, `cudnn.deterministic=True`, seeded DataLoader generators per stage,
  and a seeded sampler/mining RNG. Bit-exact GPU reproducibility is not guaranteed.
- **A2.17 Leakage enforcement in code.** `SplitData.labelled` is the only table with labels or votes. Unlabelled, val and
  test tables carry ids and paths only. Hidden labels are reached only through `SplitData.eval_labels`. It is called by
  evaluation code after each stage, and by the Stage I collapse monitor, which scores kNN on val (see D14). The monitor
  passes nothing back into training. Unit test: `test_gleason_split_has_votes_only_on_labelled`.

## Phase 2 approval: user decisions (2026-10-20)
- **D13 Augmentation:** random rot90 (0/90/180/270, uniform) replaces the fixed 180° rotation; H/V flips kept
  (`augment.rotation=rot90`, now the default). This supersedes the rotation part of A2.4.
- **D14 Collapse monitoring in Stage I**, before training (epoch -1) and after every epoch, written to `stage1_monitor.csv`:
  - From the tuples mined during the epoch: mean d_ap, d_an, d_nc, d_ac and the fraction of tuples where each term is active.
  - Embedding spread = mean pairwise squared distance between projection embeddings z of a fixed val subset
    (512 patches, seed 0, eval mode, no augmentation). Also logged: `val_mean_norm_of_mean`, the norm of the mean
    embedding (→ 1 when all z coincide).
  - kNN (k=5) accuracy and balanced accuracy on that val subset, using z, with the labelled training set as reference
    (squared Euclidean, majority of 5). Val ties are excluded from scoring.
  - If embeddings collapse, it is reported; hyperparameters are not changed to hide it.
- **D15 tau stays 0.85.** Stage III pseudo-label coverage and precision (overall, unanimous, split-vote) are reported.
  Coverage below 5% raises a flag in `metrics.json`; tau is not changed.
- **D16 Ablation "HSRL without Stage I"** (paper Table 4): `stage1.enabled=false`. Stage II trains h with CE on frozen
  ImageNet features (5 epochs, lr 1e-3), then the same Stage III.
- **D17 Supervised-only schedule confirmed:** 35 epochs, lr 1e-4, AdamW wd 1e-4, batch 32, CE on the labelled set
  (A2.15 is no longer provisional).

## Tuple census (Phase 4)
No `mhist_tuple_census.py` was provided, so the census is written from scratch (`analysis/tuple_census.py`).
- **A4.1 Labelled set** = the Stage I training set (fold's `labelled_list.csv`, `train_majority == 1`), linked votes.
- **A4.2 Tuple set A.** 100k tuples sampled uniformly with HSRL's role constraints: a uniform; p uniform over the same
  majority class, p != a; n and c uniform over the other class, n != c. Seed 0.
- **A4.3 Tuple set B.** All tuples mined in one Stage I epoch, read from `tuples_stage1.csv` (512 per epoch = 16 batches x 32).
  Epochs 0 and 29 are both reported.
- **A4.4 Linked verdict.** An ordering s_x > s_y is evaluated only if both pairs have >= 3 shared readers; otherwise it is
  "skipped" (counts reported). s_x and s_y may come from different shared-reader subsets. Equal values are a tie
  (|diff| <= 1e-9). Counts-only bounds use the patch's own q.
- **A4.5 Bridging pseudo-labels to tuples.** Pseudo-labels are on unlabelled patches, which never appear in tuples. Each
  labelled patch gets a violation rate: the fraction of its term-verdicts that are linked-violated, over all logged
  Stage I tuples and all roles. It also gets an undecided rate (counts-only). An accepted pseudo-labelled patch inherits
  the mean rate of its k=5 nearest labelled patches in the final Stage I embedding (`model_stage1.pt`, z, eval mode).
  The rate's AUROC for "wrong" (pseudo != hidden majority, ties excluded) is tested by permutation (2000).
  Also reported: within unanimous and within split-vote patches, and at core level (Spearman over cores with >= 5
  accepted patches).
- **A4.6 Statistical unit caveat.** Permutation p-values treat patches as independent. Patches within a core are
  correlated, so these p-values are optimistic; the core-level correlation is the more honest unit. Slide-level
  inference needs the other folds.

## Fold-0 approval: user decisions (2026-10-20)
- **D18 Main grid.** 4 configs × 5 seeds (0–4) × 3 folds, same monitoring, saved in `results/main/f{fold}s{seed}_{config}`.
  The fold-0 seed-0 runs from the previous round were moved there and reused: same code and config.
  Seeds change model-head initialisation, sampling, augmentation and mining. The labelled subset per fold is fixed (A1.8).
- **D19 Deviation experiments (NOT the paper's protocol)**, fold 0, seeds 0–2, in `results/deviations/`:
  `hsrl_s1e60` (Stage I 60 epochs), `hsrl_no_t2_s1e60` (matching control), `hsrl_boundary` (conf_rule=boundary, 30 epochs).
- **D20 Census** on HSRL original for all folds. It runs for every seed (15 runs), so seed variability is visible. Core level
  is primary for the pseudo-label analysis; patch level is secondary.
- **D21 No new losses.**

## Aggregation and plots
- **A3.1 Runs as units.** mean ± std (ddof=1) over all (fold, seed) runs. Paired differences use matching (fold, seed).
  The 95% t-interval over 15 pairs treats them as independent, which they are not (only 3 test-slide sets), so
  per-fold mean differences and the number of folds that agree in sign are reported as the conservative view.
- **A3.2 "Before Stage III"** = the model after Stage II (Stage I + classifier warm-up) for HSRL variants. Supervised-only
  has a single stage.
- **A3.3 Collapse and escape (Stage I monitor).** With s0 the val embedding spread before training: collapse epoch = first
  epoch with spread < 0.1·s0; escape epoch = first later epoch with spread > 0.5·s0.
- **A3.4 Core-level census statistics.** Spearman over cores with >= 5 accepted non-tie pseudo-labels, between the core's
  pseudo-label error rate and the mean violation (or counts-undecided) rate of its labelled patches. Also reported: a
  partial Spearman controlling for the core's split-vote share among accepted patches (rank residualisation), with
  two-sided permutation p-values over cores (5000).
- **A3.5 t-SNE** (fold 0, seed 0, test patches): PCA to 50 dims, then t-SNE (perplexity 30, PCA init, seed 0). Row 1 shows
  backbone features f of each config's final model, comparable across configs and what the classifier uses. Row 2 shows
  projection z (the paper's choice) after Stage I and at the end of training, for the two HSRL variants that train g.
  Silhouette (cosine, majority labels, ties excluded) is computed in the original space, not on the t-SNE map.
- **A3.6 Resumable queue** (`scripts/run_queue.py`). A run is done when its `metrics.json` exists. Incomplete run
  directories are re-run from scratch. `results/STOP` pauses the queue after the current job.
- **A3.7 Rise epoch (REPORT.md §2).** First epoch after the spread minimum at which spread > 0.5·s0, with no collapse
  threshold. Added because 5 fold-2 runs without term 2 bottom out at 0.13·s0, above the 0.1·s0 threshold of A3.3, and so
  get no escape epoch there although their curves have the same shape.

## Batch 2: user decisions (2026-10-21), all DEVIATIONS from the paper's protocol
- **D22 60-epoch Stage I on all folds.** `hsrl_s1e60` and `hsrl_no_t2_s1e60` (Stage I 60 epochs, everything else as the paper),
  5 seeds × 3 folds, in `results/deviations/`. Fold-0 seeds 0–2 come from the earlier deviation runs (same code and config);
  seeds 3–4 and folds 1–2 are new.
- **D23 Budget-matched supervised control** `supervised_e65`: supervised-only, 65 epochs (60 Stage I + 5 Stage II), lr 1e-4,
  otherwise as D17. 5 seeds × 3 folds. Stage III's 10 epochs are not added to the budget, as instructed.
- **D24 Census** on all 15 `hsrl_s1e60` runs, using mined tuples from epochs 0, 29 and 59 (`results/census_summary_s1e60/`).
- No FixMatch-type baseline and no new losses.

## Batch 3: user decisions (2026-10-22)
- **D25 Soft-label baselines**, 5 seeds × 3 folds each, in `results/soft/`:
  - `supervised_soft` / `supervised_soft_e65`: Peterson-style supervised-only with soft targets (1−q, q), 35 / 65 epochs, no
    structural training.
  - `hsrl_soft` / `hsrl_soft_s1e60`: HSRL with soft Stage II targets and majority-label tuples, Stage I 30 / 60 epochs.
    Stage III is unchanged: hard majority targets on labelled patches plus hard pseudo-labels.
  Soft targets use the votes of labelled training patches only (leakage rule unchanged).
- **D26 Pseudo-label precision at equal coverage and coverage at equal precision**, computed from the saved Stage III files of
  all runs. No retraining.
- **D27 Not now:** interval loss and changes to tuple sampling. Decisions on term 2, fixed tuple sampling and the Stage I
  schedule come from the supervisor.

## Soft targets and pseudo-label coverage (batch 3)
- **A5.1 Same labelled set as the hard-target runs.** `include_ties=false`, so tie patches stay out of the labelled training
  set, and q is never 0.5 there. *Why:* soft and hard runs then train on identical images and differ only in the target,
  which keeps the paired comparison clean. Including ties would be a separate, later choice.
- **A5.2 q = votes_g4 / n_readers** over the patch's valid binary votes, linked readers, from `labelled_list.csv`. Soft
  cross-entropy = −Σ_k t_k log p_k.
- **A5.3 Stage I reuse.** Each `hsrl_soft*` run loads the Stage I checkpoint of the hard-target run with the same fold, seed
  and Stage I schedule (`stage1.reuse_from`), and copies its monitor file. Stage I never sees Stage II/III settings, and
  training is deterministic. The loader refuses a source whose seed, model, augmentation, data or Stage I settings differ.
  Check: re-running `f2s4_hsrl` from its own checkpoint reproduced every Stage II/III prediction exactly (max |Δp| = 0).
  This saves about 2.5 h and makes Stage I identical between the soft and hard runs.
- **A5.4 Precision/coverage curves.** The unlabelled pool (identical across configs within a fold) is ranked by the Stage II
  model's p_max; ties are broken by patch_id. Coverage = top-k / pool size, with tie patches counted in the pool, as in the
  Stage III diagnostics. Precision = correct / non-tie among the top-k, against hidden majority labels (evaluation only).
  Coverage at precision p = the largest top-k fraction with precision >= p, with k >= 50 to avoid tiny-k noise. Levels:
  coverage 0.3, 0.5, 0.7, 0.8; precision 0.90, 0.93, 0.95. Supervised-only runs have no Stage III file and are not included.

## Batch 4: user decisions (2026-10-22): test of the Map1-bias explanation (REPORT §6.3)
- **D28 Map1-excluded runs** with the pre-built label set `labels_benign-drop_excl-r1` (`data.exclude_readers=[1]`), 5 seeds ×
  3 folds, in `results/excl_r1/`: supervised hard and soft (35 epochs); HSRL hard and soft Stage II (Stage I 30 epochs).
  Each soft HSRL run reuses the Stage I of the hard HSRL run with the same fold, seed and label set (A5.3).
- **D29 Within-setting comparison only.** Excluding Map1 changes which patches are kept (7,212 vs 8,897), their majority
  labels, ties, and the labelled subset (386–420 vs 470–509 used per fold). So soft vs hard is compared only within the
  Map1-excluded setting, paired on fold and seed. Against the with-Map1 runs, only the size of the soft − hard
  difference is compared, never raw metrics.
- **D30** No other runs and no new losses.
- **A6.1 Fixed across settings:** fold pairing, split procedure and seeds. The labelled subset, val and test splits are
  redrawn by the same procedure on the Map1-excluded kept patches (A1.7–A1.8), because the kept-patch set differs.

## EXPLORATORY PILOT: interval losses on frozen features (user decisions 2026-10-25; recorded before the full run)
- **D31 Scope.** The frozen-feature pilot of the supervisor's pairwise interval loss is allowed (`hsrl/pilot_frozen.py`,
  `configs/pilot_frozen.yaml`, `results/pilot_frozen/`). Integrating any proposed loss into full HSRL still needs the
  user's go-ahead.
- **D32 Features.** ImageNet EfficientNet-B2 (timm `ra_in1k`), global-pooled 1408-d features of every kept patch, eval
  mode, no augmentation, extracted once and cached. No HSRL-trained backbone, so the Stage I collapse cannot confound
  the pilot.
- **D33 Methods.**
  - Interval loss and independent worst-case loss (A7.2), each in vote modes linked, permuted and counts_only.
  - Baselines on the same features: linear probe with hard targets; linear probe with soft targets (1 − q, q); a head
    trained with HSRL terms 1 + 3; an annotator-aware classifier.
- **D34 Fixed sampling.** One set of tuples per (fold, seed), shared by every loss.
- **D35 Pre-registered success criterion.** A method succeeds if, against the best baseline, it gains at least +1 point
  in balanced accuracy or split-vote accuracy in at least 12 of 15 pairs, AND the fold-mean gain is at least +1 point
  on at least 2 of 3 folds. "Linkage matters" = linked beats permuted by the same standard.
  - Best baseline = the baseline with the highest mean over the 15 runs, chosen per metric.
  - Implementation: a pair counts only if its own difference is at least +0.010, and a fold counts only if its mean
    difference over the 5 seeds is at least +0.010.
- **A7.1 Which "two variants".** Read as the plan's two pair-based losses on the agreement interval [L, U], with
  similarity t = 1 − d/4 on L2-normalised embeddings:
  - interval (feasibility) loss: max(0, L − t)² + max(0, t − U)², from plan §3;
  - independent worst-case loss: max over s in [L, U] of s(t − 1)² + (1 − s)t², from plan §4.
- **A7.2 Pair targets per vote mode.**
  - counts_only: L, U = Fréchet bounds from q.
  - linked: pairs with at least 3 shared readers get L = U = observed agreement; others fall back to the counts-only
    bounds. This is 88% exact on fold 0.
  - permuted: as linked, after reassigning votes among each patch's observed readers (seed 1000·fold + seed). This
    keeps q, so the fallback pairs are identical to linked.
- **A7.3 Tuples.** 20 per labelled anchor: p from the same majority class, n ≠ c from the other class, drawn uniformly
  (no hard mining). Pair losses train on the four pairs of each tuple (ap, an, nc, ac). HSRL terms 1 + 3 use the tuples
  directly (α = 1, γ = 0.5).
- **A7.4 Fixed hyperparameters, chosen before any result and not tuned on validation or test.**
  - Head: Linear(1408, 512) → ReLU → Linear(512, 128) → L2-normalise. AdamW, lr 1e-3, wd 1e-4, 50 epochs over the
    fixed tuples, 256 tuples per step.
  - Features standardised with labelled-training mean and std.
  - Linear probes: full batch, AdamW, lr 1e-2, wd 1e-4, 500 steps.
  - Annotator-aware classifier: Linear(1408, 128) + ReLU, then one 2-way head per reader, trained on every observed
    (patch, reader) label (AdamW, lr 1e-3, 1000 steps). Prediction = mean of the six readers' probabilities.
  - Initialisation seeds are shared across methods within a (fold, seed); mini-batch order is identical.
- **A7.5 Evaluation.**
  - Primary: a hard-target linear probe on each head's embedding, scored on test non-tie patches (balanced accuracy,
    split-vote accuracy, unanimous accuracy, Brier).
  - Secondary: a soft-target probe on the same embedding; reader-agreement retrieval = Spearman correlation of t with
    linked agreement on 20,000 random test pairs with at least 3 shared readers (hidden test votes, evaluation only).
- **A7.6 Smoke run.** Fold 0, seed 0 was run once to time the pipeline and check training. No setting was changed after
  seeing its numbers.

## Overnight batch (user decisions 2026-10-25)
- **D36 Pilot robustness (secondary, frozen features; `configs/pilot_frozen_robust.yaml`).**
  - Repeated permutations: 5 draws (seeds 1000·fold + seed + 100000·k; draw 0 = the main pilot's draw, reproduced
    exactly).
  - Consistent reader renaming: one fixed relabelling of reader IDs for the whole dataset. It must leave linked
    results unchanged (verified at 0.000 on the smoke run).
  - The full pilot again with Map1 excluded (`results/pilot_frozen_excl_r1/`, its own feature cache, because the kept
    patch set differs).
  - The pre-registered criterion (D35) applies only to the main pilot.
- **D37 Reader-swap control for §8.** Soft vs hard with Map4 excluded (`labels_benign-drop_excl-r4`: 7,471 patches,
  against 7,212 without Map1). Map4 has similar coverage and no grading bias (Phase 0/1). Same 4 configs and Stage I
  reuse as batch 4. The soft − hard shift is compared within each setting (with Map1 / Map1 excluded / Map4 excluded)
  in `results/reader_swap_summary/`.
- **D38 Tile-size sensitivity (D9).** The 4 main configurations on 1024 px tiles (`labels_benign-drop`), 5 seeds × 3
  folds, same settings as the 512 px grid, in `results/p1024/`. About 120 labelled patches per fold.

## MHIST (user permission to train, 2026-10-31)
- **D39 MHIST runs allowed.** Raw data in `data/mhist/` (annotations.csv + images/), verified:
  3,152 PNGs at 224x224 RGB; columns Image Name, Majority Vote Label (HP / SSA), Number of Annotators who Selected
  SSA (Out of 7), Partition. Official split: 2,175 train / 977 test. HP 2,162 / SSA 990. The majority label matches
  "SSA votes ≥ 4" for every image. No patient or slide IDs are released.
- **A8.1 Label set** (`data/mhist_prepare.py`, `data/processed/mhist/labels_p10` and `labels_p100`).
  - SSA = label 1. q = SSA votes / 7, counts only; reader columns stay empty, so only counts-only vote handling is
    possible.
  - There are no ties (7 readers). "Unanimous" = 0 or 7 SSA votes (34% of images; 33% of the test set).
- **A8.2 Draws instead of folds.** The paper uses the official split, so there are no slide folds. Each "fold" k is an
  independent draw on the official train partition, with seed k:
  - validation = 10% of train (218 images), stratified;
  - labelled = 10% of train (218 images, 63 of them SSA), stratified, from the non-validation images;
  - unlabelled pool = the remaining 1,739 train images (no vote-based filtering, unlike Gleason);
  - test = the official 977 images.
  The 100% reference (`labels_p100`) labels all 1,957 non-validation train images. The paper averages 3 runs; we use
  5 draws, run k with seed k.
- **A8.3 Hyperparameters** are unchanged from the Gleason/paper settings. Images are already 224 px, as in the paper's
  MHIST setting. Augmentation as D13.
- **A8.4 Paper ablation "w/o HSRL (Triplet Loss)".** Removing the ambiguity-aware negative x_c and its margin γ removes
  both terms that involve c, leaving HSRL term 1 only (`stage1.terms=[1]`, a hard-negative triplet loss).
- **A8.5 Metrics.** Macro precision is now also reported, because the paper reports accuracy and macro P/R/F1. Macro
  recall = balanced accuracy.
- **A8.6 Label curve for supervised training** (`labels_p20`, `labels_p50`: 435 and 1,088 labelled images).
  - Same validation set per draw as at 10% and 100%: the validation draw comes first from the same seed.
  - The labelled sets are separate stratified draws, not nested (the 20% set does not contain the 10% set). Nesting is
    not needed for a learning curve averaged over 5 draws.
  - Supervised schedule unchanged (35 epochs) at every fraction, as for the 100% reference.
- **A8.7 Soft targets on MHIST** (`supervised_soft`, `hsrl_soft`): (1 − q, q) with q = SSA votes / 7, for the
  labelled images only, as in Batch 3 on Gleason (D25). `hsrl_soft` reuses the Stage I checkpoint of the hard-target
  `hsrl` run with the same draw. The reuse check now also compares `data.labelled_pct`.
- **A8.8 Census on MHIST is counts-only.** No reader identities, so every linked verdict is "skipped". Every MHIST
  image was read by the same 7 pathologists, so the counts-only bounds L = |q_i + q_j − 1|, U = 1 − |q_i − q_j| are
  exact bounds on pairwise agreement here, not an approximation as on Gleason. There are no cores (core_id = image), so
  the core-level pseudo-label analysis does not apply. The patch-level analysis uses the counts-undecided rate of the
  5 nearest labelled images.
- **D40 MHIST frozen-feature pilot, counts only (EXPLORATORY; allowed 2026-10-31).** `configs/pilot_frozen_mhist.yaml`.
  Same design and hyperparameters as the Gleason pilot (§9), fixed before running:
  - Methods: probe_hard, probe_soft, hsrl_t13 (baselines); interval_counts_only, worstcase_counts_only. No linked,
    permuted or annotator-aware methods: MHIST has no reader identities.
  - 5 labelled draws × 3 seeds = 15 pairs.
  - Success criterion: ≥ +1 point on balanced or split-vote accuracy over the best baseline in ≥ 12/15 pairs and on
    ≥ 4/5 draws (Gleason: ≥ 2/3 folds; 4/5 keeps the bar at least as strict).
  - Unlike Gleason, the interval [L, U] from vote counts is exact here (same 7 readers on every image, A8.8).
- **D41 MHIST protocol checks for the 10% gap (diagnostics, allowed 2026-10-31).** Results in `results/mhist_protocol/`,
  5 draws each; everything else as in Batch 6.
  - Best epoch on test: `eval.per_epoch_test=true` logs val and test metrics after every epoch (`epoch_eval.csv`).
    It is never used for training or selection. It measures how much choosing the epoch on the test set would add.
    Runs: supervised, and HSRL with the Batch 6 Stage I reused (Stage II and III epochs logged).
  - Input size 288 px: `augment.resize=288` (EfficientNet-B2's pretrained test size; MHIST images are 224 px, so this
    upsamples). Supervised and full HSRL (Stage I retrained).
  - Labelled set = 10% of all 3,152 images (315 labelled, `labels_p10all`) instead of 10% of train (218). Same
    validation set. Supervised and full HSRL.
- **D42 MHIST pilot on fine-tuned features (EXPLORATORY; user go-ahead 2026-10-31; recorded before running).**
  `configs/pilot_ft_mhist.yaml`, results in `results/pilot_ft_mhist/`. It tests whether the D40 gain survives better
  features.
  - Features: draw k uses the backbone f of `results/mhist/f{k}s{k}_supervised/model_final.pt`. That run is end-to-end
    CE for 35 epochs on draw k's 218 labelled images (hard targets, official split). Features are the 1408-d pooled
    output in eval mode, with no augmentation and bf16, for all 3,152 images. They are cached per draw
    (`data/processed/mhist/features_effb2_ft_supervised_draw{k}.npz`).
  - Leakage guard (`check_backbone_source`): the run must be finished, supervised, MHIST, the same draw and the same
    labelled set. The only labels the backbone has seen are those of the pilot's own labelled images.
  - Everything else is inherited unchanged from D40: methods, head, probe, tuples, seeds, and the criterion (≥ +1 point
    on balanced or split-vote accuracy over the best baseline in ≥ 12/15 pairs and ≥ 4/5 draws).
  - Known caveat: the backbone was fit to the labelled images, so their features separate more cleanly than test
    features. This affects every method equally. Sanity anchor: `probe_hard` should land near the supervised model's
    own test accuracy (76.7%).
  - Reading, fixed now: if `interval_counts_only` meets the criterion, the frozen-feature gain holds on fine-tuned
    features, which supports a full-HSRL test (that test still needs the user's go-ahead). If it does not, the D40 gain
    is specific to ImageNet features. Either outcome is reported.
- **D43 MHIST random-split check for the 10% gap (diagnostic; user go-ahead 2026-10-31; recorded before running).**
  `data/mhist_prepare.py --split random` → `labels_p10rs`, `labels_p100rs`; runs in `results/mhist_randsplit/`.
  - Per draw k, a random image-level test set of 977 images (the official size) is drawn from all 3,152 images,
    stratified by majority label (670 HP, 307 SSA; 31.4% SSA, against 36.8% in the official test set). RNG
    [20261031, k, 1]. The other 2,175 images are train. Validation (218) and labelled (218) sets are then drawn from
    them exactly as in A8.2.
  - Stratified, because the paper does not say how a non-official split would be made, and stratification is the
    common default.
  - Runs, 5 draws: supervised 10%, HSRL 10%, HSRL without Stage I 10%, and supervised 100% (1,957 labelled). Batch 6
    settings otherwise.
  - Caveats: MHIST has no patient or slide IDs, so a random image split can put images of one patient or polyp on both
    sides. The paper does not say whether its split avoids that. Test sets differ per draw and from the official one,
    so comparisons with `results/mhist` are of means, not paired.
  - Reading, fixed now: the random-split explanation predicts that every configuration rises by about 3–4 points. It
    only explains the paper's numbers if the paper's pattern also appears: supervised 100% near 86.0, and HSRL 10% near
    86.2 and well above supervised 10%. If HSRL 10% stays about level with supervised 10% here too, a random split
    explains part of the absolute gap but not the paper's HSRL advantage.
- **D44 Step 1 of the extension plan: does the joint four-image loss differ from the pairwise worst case? (analysis
  only, no training; written 2026-11-01, before the full run.)** `analysis/joint_check.py`, results in
  `results/joint_check/`.
  - Question: plan §4's joint loss only differs from its matched independent baseline (each pair's worst case taken
    alone, plan §4 last part) when the six pairwise worst cases cannot hold together. If that almost never happens on
    real tuples, the joint loss reduces to the independent one, and building it would add nothing on these data.
  - Embeddings: end of Stage I of the existing HSRL runs (`model_stage1.pt`; 5 MHIST draws, 15 Gleason fold × seed
    runs). t_ij = 1 − d_ij / 4 as in the plan. Caveat: these are embeddings trained with majority-label tuples. A
    network trained with the joint loss would end in a different geometry; this measures the starting situation.
  - Tuples: those HSRL mined in the last Stage I epoch (fixed tuple sampling, plan §5), plus 1,000 random role-valid
    tuples per run. An embedding-free scope measure (how many of the 2^m pairwise worst cases are jointly feasible) on
    200 tuples per set.
  - Allocation models: MHIST exact (integer, 7 readers, solved by MILP) and the LP relaxation; Gleason relaxation only.
    On Gleason the readers differ between cores, so the relaxation is a common-population model there, not a
    guaranteed bound (plan §2).
  - Votes: labelled training images only (the tuple members are checked against the labelled list).
  - Reading, fixed in the script before any data were seen: primary = MHIST, mined tuples, exact counts, mean over the
    5 draws. The joint loss has something to act on if the joint worst case is below the independent one in ≥ 10% of
    tuples AND those gaps average ≥ 5% of the loss. Thresholds are a judgement: below 1 tuple in 10, the joint loss
    would behave like the independent one almost everywhere, and a training effect would be hard to detect with 5
    draws. Gleason is reported alongside as secondary (model caveat above).
  - Disclosure: a smoke test on MHIST draw 0 (with a smaller random set) was run after the criterion was written and
    showed 12.9% of mined tuples with a gap, averaging 6.9% of the loss. The thresholds were not changed after that.
  - If met: building the joint loss is justified (still needs the user's go-ahead). If not: step 2 starts
    with supported ordering and the interval loss, and the joint loss is set aside for these datasets.
- **D45 Extension plan step 2: annotation-aware Stage I losses inside full HSRL (user go-ahead 2026-11-01; recorded
  before running).** Batches 10 (`results/mhist_ext/`) and 11 (`results/gleason_ext/`); losses in `hsrl/losses.py`,
  vote plumbing in `hsrl/stages.py` (`labelled_votes`, `tuple_votes`).
  - What changes (plan §5): only Stage I's structural loss. Backbone, head, tuple mining (HSRL's: majority labels +
    embedding hardness, fixed sampling), schedule (30 epochs, lr 1e-4), Stage II with soft targets (1 − q, q), and
    Stage III (τ = 0.85, hard labelled targets) stay as in the matched baseline `hsrl_soft` (Batch 7 on MHIST,
    Batch 3 on Gleason). Nothing is tuned.
  - `supported` (plan §3): HSRL's three hinges, each kept only when the votes guarantee its ordering (L_x > U_y + 1e-6;
    term 1: s_ap > s_an, term 2: s_ap > s_nc, term 3: s_ap > s_ac, as in the census). Undecided and contradicted
    orderings are dropped, not reversed. Margins stay α/β/γ and the mean is over tuples, so a kept hinge has exactly
    HSRL's gradient (selection only; turning the guaranteed gap into a margin is left for a sensitivity study).
    Term 2 choice the plan asks us to state: term 2 is read as the ordering s_ap > s_nc and filtered like the others;
    it is not kept as a separate regulariser.
  - Matched controls (plan §7, "match the number of selected tuples"): `supported_random` keeps the same number of
    hinges per term and batch at random; `supported_conf` keeps the same number from the tuples whose term images
    have the most extreme votes (mean |2q − 1|; ordinary confidence filtering). Own RNG stream, so mining is unchanged.
  - `interval` (plan §3) and `worstcase` (plan §4, independent worst-case pair loss): on the six pairs of every mined
    tuple, bounds from the vote mode. `joint` (plan §4): exact integer allocation of MHIST's 7 readers (MILP; Step 1
    found the LP relaxation identical on every MHIST tuple), maximiser held fixed per step (subgradient); tuples with
    ≤ 2 split-vote images use the closed form (identical by construction, tested on 500 cases).
  - Vote modes: MHIST counts only. Gleason (Batch 11, supported ordering only): `linked` (observed shared-reader
    agreement where ≥ 3 readers are shared, else counts bounds; as in the census and pilot), `permuted` (votes
    reassigned within each image, redrawn per seed: vote_seed = seed), `counts_only`. Votes of labelled training
    images only (LEAKAGE RULE).
  - Runs: MHIST draws 0–4 (seed = draw, as Batch 6), 6 losses → 30 runs. Gleason folds 0–2 × seeds 0–1 (budget:
    ~8 min per run), 3 vote modes → 18 runs. Baselines reused: `results/mhist/*_hsrl_soft`, `results/soft/*_hsrl_soft`.
  - Reading, fixed now. Primary metric balanced accuracy, paired with `hsrl_soft` on the same draw / fold and seed.
    1. A loss improves on HSRL's structural supervision if the mean gain is ≥ +1.0 point and the gain is positive in
       ≥ 4/5 MHIST draws.
    2. A `supported` gain is credited to the certificate only if `supported` also beats both matched controls by the
       same standard; otherwise it is "fewer or easier hinges".
    3. Joint compatibility matters only if `joint` beats `worstcase` by the same standard.
    4. Gleason: reader linkage matters if `supported_linked` − `supported_permuted` is ≥ +1.0 point on average,
       positive in ≥ 5/6 runs and in all 3 fold means. Counts-only is reported alongside.
    Secondary: accuracy, AUROC, Brier, split-vote accuracy, pseudo-label precision at equal coverage. With 5 draws /
    6 runs only effects of about 1–2 points or more are detectable; a null means "no effect that large".
- **D46 Five more MHIST draws and an HSRL rerun control (user go-ahead 2026-11-01, "yes do both"; recorded before
  running).** Batch 13 (`results/mhist_d10/`) and Batch 14 (`results/mhist_rerun/`).
  - Why: on the D45 differences (paired SD about 1.5 points), the 95% interval is about ±1.9 points with 5 draws and
    ±1.1 with 10. A loss with no effect passes "≥ +1.0 and ≥ 4/5" by chance about 6% of the time, and "≥ +1.0 and
    ≥ 8/10" about 1%.
  - Data: draws 5–9 from `data/mhist_prepare.py --draws 10` (draw k uses seed [20261031, k]). Draws 0–4 were
    regenerated and checked byte-identical before draws 5–9 were added. Two draws' labelled sets share 6–14% of their
    images (mean 9.9%). All draws use the same official test set (977 images), so more draws average over labelled
    sets and training randomness, not over test images.
  - Runs, draws 5–9 (seed = draw, settings as Batches 6, 7 and 10): `hsrl`, `hsrl_soft` (reuses that draw's `hsrl`
    Stage I), `supervised`, `supervised_soft` and the six D45 losses.
  - Rerun control, draws 0–9: HSRL retrained with seed 100 + k (`hsrl_rerun`, then `hsrl_soft_rerun` reusing its
    Stage I). It measures how far a plain rerun of HSRL moves the score. §12.12's "gains only on HSRL's weak draws"
    could be regression to the mean: after an unlucky HSRL run, any rerun tends to score higher.
  - Reading, fixed now (balanced accuracy, paired with `hsrl_soft` on the same draw):
    1. Primary: D45 criteria 1–3 on 10 draws, with "mean ≥ +1.0 and positive in ≥ 8/10 draws".
    2. Replication: draws 5–9 alone, with the original rule (≥ +1.0 and ≥ 4/5). The 5-draw verdicts in §12.12 stand
       as recorded; all three views are reported.
    3. Weak-draw pattern: weak draws = the 5 draws with the lowest `hsrl_soft` balanced accuracy. The pattern counts
       as real only if, on the weak draws, the mean of the six losses beats `hsrl_soft_rerun` by ≥ +1.0 point.
       Otherwise it is attributed to rerun noise.
    4. Secondary: HSRL − supervised (hard and soft targets) on 10 draws.
- **D47 Certified gap as a margin (plan §3: "its conversion into a ranking loss is a modelling choice that needs
  sensitivity analysis"; user go-ahead 2026-11-01; recorded before running).** Batch 12 (`results/mhist_margin/`,
  `results/gleason_margin/`). Only the margin of supported ordering changes (`stage1.margin`). Hinge selection,
  mining, schedule and Stages II–III are as in `supported` (D45). Nothing is tuned.
  - `gap`: margin = HSRL's margin (α, β, γ) × the guaranteed agreement gap g = L_x − U_y ∈ (0, 1]. It is never larger
    than HSRL's; weakly supported orderings get a small margin.
  - `gap_shuffled` (control): the same margins, permuted at random among the term's certified tuples in each batch.
    Same hinges and same margin distribution; only the tuple-specific information is removed.
  - `similarity`: the gap on the plan's similarity scale t = 1 − d/4, i.e. a squared-distance margin of 4g (up to 4,
    larger than HSRL's).
  - Runs: MHIST draws 0–9 × {gap, gap_shuffled, similarity}; Gleason linked votes, folds 0–2 × seeds 0–1, `gap` only.
  - Reading, fixed now (balanced accuracy, paired):
    1. MHIST: a margin variant improves on HSRL if it beats `hsrl_soft` by ≥ +1.0 on average and in ≥ 8/10 draws.
    2. The margin itself is credited only if `gap` also beats `supported` (fixed margins) and `gap_shuffled` by the
       same standard.
    3. Gleason: `gap` − `supported_linked` ≥ +1.0, positive in ≥ 5/6 runs and in all three fold means.
    Secondary as in D45.
- **D48 Can any protocol reproduce the paper's MHIST numbers? (diagnostic; user go-ahead 2026-11-06, "we can spend a
  night on this one"; recorded before running).** Batch 15, `results/mhist_paperproto/`, reading in
  `analysis/paper_protocol_check.py` → `results/mhist_paper_protocol_summary/verdict.md`.
  - Why: the professor asked us to treat the paper's numbers as the baseline. Ours are about 8.6 points lower at 10%
    labels (§12), and no single protocol change tested so far closes that (§12.6, §12.10). This batch tests combinations,
    judged against the paper's whole MHIST table, not one number. Choosing a setting because it scores well on the test
    set is exactly what this has to avoid, so the conditions and the rule are fixed here.
  - Conditions (5 draws, seed = draw, Batch 6 settings otherwise):
    - **A_rs**: random image-level split (the D43 test sets) + labelled = 10% of all 3,152 images (315), as in D41(b).
      Both are readings of the paper's text, which says neither which test set nor 10% of what.
    - **B_rs**: A_rs's runs at the epoch with the highest test accuracy (per-epoch test log as D41(a); Stage II and III
      epochs for the HSRL variants). Invalid as a protocol: an upper bound on what test-set model selection adds.
    - **C_rs**: A_rs + the 977 test images (paths only: no labels, no votes) added to the unlabelled pool that Stage III
      pseudo-labels (`data/mhist_prepare.py --transductive`, label sets `*_tr`). Stage I and II use labelled images only,
      so they are unchanged (checked in the verdict: same Stage I weights, same Stage II test predictions). Invalid as an
      inductive protocol; tested because some semi-supervised papers train transductively. Test votes never enter
      training (LEAKAGE RULE): the pool file has no label or vote columns and Stage III selects by model confidence.
    - **A_off / C_off**: the same on the official split. A_off = 10% of all images labelled (D41(b) runs for HSRL and
      supervised 10%, plus the two ablations run here); C_off = A_off + test images in the pool.
  - Configurations: HSRL, HSRL w/o Stage I, HSRL triplet only (the paper's Table 4), supervised 10% (our anchor, not in
    the paper) and supervised 100%. Supervised training has no unlabelled data, so its C values are its A values.
  - Reused, not rerun (checked file by file before running: identical val, test and labelled sets):
    `results/mhist_randsplit/*_supervised_full` (supervised 100% for A_rs, B_rs and C_rs), `results/mhist/*_supervised_full`
    (A_off, C_off), `results/mhist_protocol/*_hsrl_all10` and `*_supervised_all10` (A_off). The supervised runs were not
    logged per epoch, so their B value is shown as a lower bound (the last epoch is one of the candidates).
  - Changed from the first proposal, before running: 288 px input is left out because the paper states 224 px input;
    dropping the validation set is left out because it would add only 218 images (about 0.2 points by the label curve,
    §12.2) and the validation set gives the legitimate best-validation-epoch column. C is also run on the official
    split, because supervised 100% matches the paper only there (84.5 official, 88.3 random split, paper 86.0).
  - Reading, fixed now (test accuracy, mean over 5 draws; F1 alongside):
    1. A configuration matches the paper if its mean is within 2.0 points of the paper's value (HSRL 86.18, w/o Stage I
       81.17, triplet only 83.42, supervised 100% 86.0). 2.0 is about 2 standard errors of a 5-draw mean at the draw SD
       we see (about 2) and about twice the paper's own ±0.94. It is a judgement, not a test.
    2. A condition reproduces the paper's 10% table if HSRL, w/o Stage I and triplet only all match; the full pattern if
       supervised 100% matches too; the headline only if HSRL matches but the table does not.
    3. If A_rs or A_off reproduces the 10% table, a legitimate unreported protocol is consistent with the paper, and that
       protocol is the one to compare against 86.18. If only B or C does, the paper's numbers are consistent only with
       using the test set, and 86.18 is not a fair target. If none does, no tested protocol reproduces them and the
       paired comparisons on our protocol stay the evidence.
    4. Known before running: the random split's supervised 100% is 88.3, 2.3 points above the paper, so A_rs, B_rs and C_rs
       cannot reach the full pattern under rule 1; for them the question is the 10% table.
  - Caveats: six conditions are compared, so one could land within 2 points by chance. A match shows consistency, not
    what the authors did. MHIST has no patient IDs, and the random split can put images of one polyp on both sides.
  - Estimated runtime: 60 runs, about 5.2 h on the RTX 5050 (A+B 2.5 h, C_rs 1.0 h, official-split part 1.6 h; the
    per-epoch test log adds about 23 s per logged epoch). Order: A+B first, then C_rs, then the official-split part, so
    an interrupted night still leaves complete conditions.
  - Outcome (2026-11-07, run 23:54–04:47, 60/60 runs, recomputed from the saved predictions): no condition reproduces
    the 10% table. C_rs is headline only (HSRL 84.3, 1.9 below). See REPORT §12.14. Post-run fix, wording only: the
    automatic reading line in `verdict.md` counted a headline-only match as consistent with the paper. It now applies
    rule 3 as written above, which judges the 10% table. The per-run numbers are unchanged.
- **D49 Next steps of the extension plan on MHIST (user go-ahead 2026-11-09: "carry out the next steps of the plan on
  mhist ... start the run when i will tell you to"; recorded before running).** Batch 16, `results/mhist_plan/`,
  `scripts/run_queue.py --only plan`. Readings: `analysis/plan_mhist_baselines_check.py` → `results/mhist_plan_summary/verdict.md`.
  - Why: the plan's §5–§7 still had open items on MHIST after D45–D47:
    - the agreement-weighting baseline and the closest published probabilistic-label baseline (§7);
    - the term-2 decision ("retain it as a separate regulariser and ablate it, or replace", §5);
    - "test whether removing the contradictory constraints improves pseudo-label precision at matched coverage" (§6);
    - exact counts versus the relaxation inside training (§7);
    - the shared pseudo-label threshold study (§5).
    Not applicable on MHIST: the linkage experiments, because there are no reader IDs.
  - Common settings: draws 0–9 (seed = draw); soft Stage II targets. Mining, schedule and Stage III are as D45.
    Matched baseline `hsrl_soft`. Nothing is tuned. Votes of labelled training images only (LEAKAGE RULE).
  - Part 1, baselines of plan §7:
    - `agree_weighted`: HSRL's three hinges on every mined tuple, each weighted by w = mean |2q − 1| over the term's
      images. This is the soft counterpart of `supported_conf`'s ranking score. Weights are divided by their batch
      mean per term, so the loss scale matches HSRL.
    - `inml`: Huai et al., KDD 2018 (plan ref. [3]), instance-wise InML. For a triplet (i; j, k), i is pushed closer
      to whichever of j, k has the nearer vote fraction q: max(0, d(i, near) − d(i, far) + 1), with a unit margin as in
      the paper. This is their Eqs. 3–4, the subsets R1–R4.
    - InML tie handling: a triplet is enforced only where every tie-breaking of the paper's sort gives the same
      direction, |q_i − q_j| ≠ |q_i − q_k|. The paper's optional binning is not used.
    - InML adaptations: the Mahalanobis metric and its nuclear-norm regulariser are replaced by the network's
      squared distance on normalised embeddings, with weight decay as regulariser. The full triplet set is replaced by
      the three anchor triplets (a; p, n), (a; p, c) and (a; n, c) of HSRL's mined tuples (fixed sampling, plan §5).
      These are summed per tuple and averaged over tuples. Checked against R1–R4 on every vote combination
      (`tests/test_plan_d49.py`).
  - Part 2, term 2 (plan §5):
    - `hsrl_soft_no_t2`: HSRL terms 1 and 3 on every tuple, with no votes. It reuses Stage I of
      `results/mhist/*_hsrl_no_t2` for draws 0–4 and of a new hard-target `hsrl_no_t2` for draws 5–9.
    - `supported_t2reg`: terms 1 and 3 certified; term 2 kept on every tuple as a separate unfiltered regulariser
      (`stage1.free_terms=[2]`). This is the plan's other option. D45 filtered term 2 like the others.
  - Part 3, contradicted constraints (plan §6):
    - `drop_contradicted`: every hinge except those whose ordering the votes prove false (L_y > U_x, the census's
      "contradicted").
    - `drop_random`: drops the same number of hinges per term and batch at random.
    - Known before running: on MHIST only term 2 is ever contradicted (13–18% of mined tuples, §12.4). So this removes
      about 15% of term-2 hinges, and a small effect is expected.
  - Part 4, `joint_relax`: the joint loss with the LP relaxation instead of the exact 7-reader MILP, draws 0–4. It is
    compared with `results/mhist_ext/*_joint`. D44 found the two give the same value on every MHIST tuple, so any
    difference can come only from ties between optimal allocations. Stage I time per epoch is reported.
  - Part 5, threshold study: τ ∈ {0.70, 0.95} for `hsrl_soft` and `supported`, with τ = 0.85 being the existing runs.
    - Stage I is reused from the τ = 0.85 runs, so only Stages II–III train.
    - The grid was fixed after looking only at how much of the pool existing Stage II models accept: about 63%, 30% and
      5% at τ = 0.70, 0.85 and 0.95 with soft targets. No labels were used.
  - Reading, fixed now. Balanced accuracy is paired by draw. Rule as D46: mean ≥ +1.0 point and positive in ≥ 8/10
    draws.
    1. Agreement weighting: `agree_weighted` − `hsrl_soft` is reported. Each D45 loss (supported, interval,
       worstcase, joint) is credited "beyond agreement weighting" only if it beats `agree_weighted` by the rule.
    2. Published baseline: `inml` − `hsrl_soft` and `inml` − `supervised_soft` are reported. Each D45 loss is credited
       "beyond the published baseline" only if it beats `inml` by the rule.
    3. Term 2:
       - `hsrl_soft_no_t2` − `hsrl_soft` shows whether dropping term 2 alone helps.
       - Supported ordering's certificate is credited beyond removing term 2 only if `supported` − `hsrl_soft_no_t2`
         passes.
       - Term 2 as a regulariser (`supported_t2reg` − `supported`) "helps" if it passes the rule, and "hurts" if the
         mean is ≤ −1.0 with ≤ 2/10 draws positive. Otherwise it has no measurable effect.
       - `hsrl_no_t2` − `hsrl` (hard targets, 10 draws) is secondary.
    4. Contradicted constraints: the primary measure is pseudo-label precision at 70% coverage. `drop_contradicted` is
       credited if it beats both `hsrl_soft` and `drop_random` by ≥ +1.0 point in ≥ 8/10 draws. Balanced accuracy is
       judged by the rule alongside.
    5. Relaxation: the relaxation "changes the result" if |mean| ≥ 1.0 with the same sign in ≥ 4/5 draws. Also
       reported: identical test predictions (count) and the Stage I time ratio.
    6. Threshold: the τ = 0.85 conclusion (`supported` − `hsrl_soft` = +1.0, 7/10) is "robust to τ" if the mean
       difference has the same sign at all three τ. Otherwise it is "τ-dependent". No τ is selected: picking τ from
       test results would be test-set model selection, so the paper's 0.85 stays the reported setting.
    - Secondary: accuracy, macro F1, Brier, pseudo-label coverage and precision at τ, InML's enforced-triplet share,
      and the share of hinges kept per term.
    - Checks: Stage II test predictions of every τ run should equal those of its τ = 0.85 run (same Stage I and seed).
  - Caveats:
    - About 20 judged comparisons. At roughly 1% false passes each (D46), about 0.2 false passes are expected.
    - All draws share one test set.
    - The agreement-weighting definition and the InML adaptation are our choices, stated above.
  - Runtime: 110 runs on the RTX 5050, settings as Batches 10–14 (batch 32, bf16, peak 2.4 GB of 8). About 5.6 h:
    part 1 1.2 h, part 2 1.3 h, part 3 1.2 h, part 4 0.35 h, part 5 1.45 h. Parts run in that order, so a short night
    still leaves complete parts.
  - Outcome (2026-11-09):
    - Batch 16 ran 02:58–08:12, all 110 runs ok, about 5.2 h.
    - Readings in REPORT §12.15.
    - Post-run fix, formatting only: the τ table printed coverage / precision as `np.float64(...)`. Numbers unchanged.
- **D50 Supported-order tuple sampling (plan §5; user 2026-11-09 at launch of Batch 16: "run the next part of the plan
  too if time allows"; recorded before running).** Batch 17, `results/mhist_sampling/`, `scripts/run_queue.py --only
  sampling`; module `hsrl/sampling.py` (structural-loss interface, so the training loop is unchanged).
  - What: plan §5 says sampling changes come after the fixed-sampling loss comparisons (D45–D49), and asks that
    supported-order sampling be compared "with the same sampling applied to the original structural loss".
  - `sampled` design:
    - p is HSRL's own random same-class choice, so the mining RNG stream is unchanged.
    - n is the nearest different-class image whose ordering s_ap > s_an the votes certify (L_ap > U_an).
    - c is the second-nearest such image.
    - HSRL's original loss (Eq. 5, all three terms, α/β/γ) is applied to these tuples.
    - Terms 1 and 3 are therefore certified on every tuple; term 2 is left unfiltered, as in the original loss.
    - Anchors with fewer than two certified negatives get no tuple.
    - Counts-only bounds (exact on MHIST). `stage1.log_tuples=false`, because the per-tuple log describes the sampled
      tuples, not the mined ones.
  - Runs: draws 0–4 (seed = draw), soft Stage II targets, Stage III as D45, about 4 min each.
  - Time rule, fixed now: the part starts only if Batch 16 has finished by 08:36 on 2026-11-09. Then it ends by about
    08:58, inside the user's 6-hour window from the 02:58 launch. Otherwise it stays prepared and is not run.
  - Reading (5 draws, rule as D45: mean ≥ +1.0 balanced accuracy and positive in ≥ 4/5 draws):
    - `sampled` − `hsrl_soft` measures the effect of choosing tuples by the votes, with the original loss.
    - `sampled` − `supported` compares choosing tuples by the votes with filtering HSRL's mined tuples.
    - Secondary: the share of anchors that get a tuple, collapse, and pseudo-label precision at 70% coverage.
    - With 5 draws only effects of about 1–2 points are detectable. A null means no effect that large.
  - Amendment (2026-11-09 ~03:10, before any Batch 17 run; the user extended the window: "you can run stuff till
    10:30, as i need my laptop at 11 am"):
    - Draws 0–9 instead of 0–4.
    - A second arm, `sampled_interval`: the same sampling with the plan's interval loss (§3) on the six pairs of the
      sampled tuples, with counts-only bounds. This is plan §5's comparison of a new loss against the original loss
      under the same sampling.
    - Order: all ten `sampled` runs first, then the ten `sampled_interval` runs. 20 runs, about 76 min.
    - Time rule: Batch 17 starts only if Batch 16 has finished by 10:00. No training job starts after 10:20
      (`run_queue.py --stop-after 10:20`), so everything ends by about 10:27. If Batch 16 were still running at 10:25,
      `results/STOP` is created so it stops after its current run.
    - Readings replace the 5-draw ones above. Same rule as D49: mean ≥ +1.0 balanced accuracy and positive in ≥ 8/10
      draws. A comparison is judged only with all 10 draws present, otherwise it is reported as incomplete.
      - `sampled` − `hsrl_soft`: choosing tuples by the votes, with the original loss.
      - `sampled` − `supported`: choosing tuples vs filtering HSRL's mined tuples.
      - `sampled_interval` − `sampled`: the new loss vs the original loss under the same sampling (plan §5).
      - `sampled_interval` − `interval`: what the sampling adds for the interval loss.
    - Secondary: precision at 70% coverage for the same four comparisons, the share of anchors with a tuple, and
      collapse.
  - Outcome (2026-11-09):
    - Batch 17 ran 08:13–09:23, all 20 runs ok. Inside the time rule: no job ran after 09:23, and no STOP was needed.
    - Readings in REPORT §12.16.
    - The votes-only term-2 check in §12.16 is exploratory and was not pre-registered.
- **D51 Vote-preserving Stage III, "pseudo-votes", on MHIST (user go-ahead 2026-11-10: "start the next runs, you have
  my permission"; recorded before running).** Batch 18, `results/mhist_votes/`, `scripts/run_queue.py --only next`.
  Readings: `analysis/pseudo_votes_check.py` → `results/mhist_pseudo_votes_summary/verdict.md`.
  - Why (from saved runs, no training; 2026-11-10):
    - HSRL's Stage III uses hard labels for the labelled images and hard pseudo-labels above τ = 0.85.
    - After it, the model follows the pathologists' vote share less closely than plain supervised training with soft
      labels does. Soft Brier (SB, defined below): `hsrl_soft` 0.088 against `supervised_soft` 0.068, worse in 10/10
      draws.
    - The threshold also leaves the ambiguous pool images out of Stage III.
  - What changes: Stage III only. Additive options in `hsrl/stages.py`, all off by default:
    - `stage3.pseudo_targets=soft`: the Stage II model's class probabilities are the targets of the accepted pool
      images, instead of their arg-max class.
    - `stage3.pseudo_temperature`: optional sharpening of those probabilities, p^(1/T) renormalised.
    - `stage3.tau=0.0` accepts the whole pool; `stage3.tau=1.0` accepts nothing.
    - `supervised.then_stage3=true` (`hsrl/train.py`): Stage III started from the supervised model.
    - No vote or label of an unlabelled or test image is read (LEAKAGE RULE). Pseudo-votes are model outputs.
  - Check before running: with the options off, a rerun of `results/mhist/f0s0_hsrl_soft` on the edited code gives
    byte-identical Stage II, Stage III and pseudo-label files.
  - Common settings: draws 0–9 (seed = draw), Stage III schedule as the paper (10 epochs, lr 1e-5). Nothing is tuned.
    HSRL-based runs reuse the draw's Stage I and have soft Stage II targets, so they differ from `hsrl_soft` in
    Stage III only.
  - Configurations, 10 runs each, in this order:
    - `pv_all` (the method): soft labelled targets, soft pseudo-labels, whole pool.
    - `pv_softlab`: soft labelled targets; hard pseudo-labels at τ = 0.85.
    - `pv_softpseudo`: soft labelled targets; soft pseudo-labels at τ = 0.85.
    - `pv_none`: soft labelled targets; no pool images. This separates extra training from the use of the pool.
    - `supsoft_pv_all`: plain supervised soft-label training (35 epochs), then `pv_all`'s Stage III.
    - `supsoft_none`: the same, with no pool images.
    - `pv_all_sharp`: `pv_all` with T = 0.5 (the MixMatch default; not tuned).
    - `hard_all`: HSRL's own rule on the whole pool (hard labelled targets, hard pseudo-labels, τ = 0).
    - `interval_pv_all`: `pv_all` on the interval Stage I (D45).
    - References, not rerun: `supervised_soft`, `hsrl_soft`, `interval`.
  - Metrics, from each run's saved final test predictions:
    - BA: balanced accuracy against the majority label.
    - SB ("soft Brier"): mean squared difference between the predicted SSA probability and the SSA vote share
      q = votes / 7 on the 977 test images. Test votes are used for evaluation only.
  - Rules, fixed now, paired by draw:
    - BA gain: mean ≥ +1.0 point and higher in ≥ 8/10 draws (as D46–D50). BA loss: mean ≤ −1.0 and higher in ≤ 2/10.
    - SB better: mean ≤ −0.010 and lower in ≥ 8/10 draws. SB worse: mean ≥ +0.010 and lower in ≤ 2/10.
    - The SB threshold is half the gap between `hsrl_soft` and `supervised_soft` (0.020). A plain rerun of `hsrl_soft`
      with another seed moves SB by 0.006 on average (paired SD 0.008, mean −0.001), and is lower in 7/10 draws.
    - The thresholds were set after seeing the reference runs' values and before any Batch 18 run.
  - Readings:
    1. Main, `pv_all` − `hsrl_soft`: vote-preserving Stage III "works" if SB is better and BA is not a loss. It
       "also gains accuracy" only with a BA gain.
    2. Does the pool add anything: `pv_all` − `pv_none` and `supsoft_pv_all` − `supsoft_none`. The pool is credited
       only with a BA gain or an SB better.
    3. Against the plain soft-label baseline: `pv_all`, `supsoft_pv_all` and `interval_pv_all`, each minus
       `supervised_soft`. A method beats it only with a BA gain, or an SB better without a BA loss.
    4. Components, one change at a time: `pv_softlab` − `hsrl_soft`; `pv_softpseudo` − `pv_softlab`; `pv_all` −
       `pv_softpseudo`; `pv_all_sharp` − `pv_all`; `hard_all` − `hsrl_soft`; `pv_all` − `hard_all`.
    5. Stage I: `interval_pv_all` − `pv_all` and − `interval`.
    - Secondary: accuracy, Brier against the majority label, AUROC of the model's uncertainty for flagging
      non-unanimous images, accuracy on the more confident half, accuracy by vote margin (7–0, 6–1, 5–2, 4–3).
    - Checks: Stage II test predictions of every HSRL-based run equal those of its reference run, and the supervised
      stage of the `supsoft` runs equals `supervised_soft` (same seed, deterministic).
  - Caveats:
    - 17 judged comparisons on two metrics. All draws share one test set.
    - With the student started from the teacher and unsharpened targets, the pool term is a consistency loss under
      augmentation, not entropy minimisation. A small effect on accuracy is the expected outcome.
    - SB depends on calibration; it is not a diagnostic accuracy.
  - Runtime: 90 runs on the RTX 5050 (batch 32, bf16, peak 2.4 GB of 8, as before). About 1.8–3.2 min per run, about
    3.8 h in total. The queue is resumable at run level: `results/STOP` stops it after the current run, a killed run
    is redone, and the same command continues.
  - Runtime correction (2026-11-11 00:50, after the first runs): whole-pool runs take about 350 s, not 2–3 min,
    because Stage III then trains on 1,957 images per epoch. Batch 18 therefore takes about 6.7 h.
  - Incident (2026-11-11): the first run, `f0s0_pv_all`, failed in Stage III epoch 7 with "CUDA error: out of memory"
    from the pinned host-memory allocator. That happened while three CPU smoke tests of D52 ran beside it, with 15.7 GB
    of RAM on the machine. Every later run succeeded. A second pass (`votes_retry`) reruns it from scratch with the same
    settings; nothing else changes. No heavy job runs beside the queue from now on.
- **D52 Reader models on Gleason, real vs shuffled reader identities (user go-ahead 2026-11-10, item 3 of the next runs;
  recorded before running).** Batch 19, `results/gleason_readers/`, part `readers` of `scripts/run_queue.py --only next`.
  Code: `hsrl/readers.py` (`method=reader_heads`), `configs/readers_gleason.yaml`. Readings: `analysis/per_pathologist_check.py`
  → `results/gleason_per_pathologist_summary/verdict.md`.
  - Why:
    - Every vote-aware Stage I loss used reader identity only through pairwise agreement between images, and real
      identities did no better than shuffled ones (§9, §12.12).
    - In the frozen pilot the strongest same-feature baseline was a classifier with one output per pathologist
      (Brier 0.188 against 0.267).
    - Gleason has a pathologist with a known grading bias (Map1, §8), which a per-pathologist output can absorb.
    - This tests identity directly, in a full fine-tuned model.
  - Models, trained end to end on the labelled patches with the supervised baseline's schedule (35 epochs, AdamW lr 1e-4,
    batch 32, the same loader stream, so the same batches and augmentations as `supervised_soft` for a given seed):
    - `heads`: one linear output per pathologist on the backbone features.
    - `bias`: one shared linear output s(x), and per pathologist a scale and a bias: logit_r = a_r · s(x) + b_r
      (initialised at a = 1, b = 0).
    - Loss: for each labelled patch, the mean binary cross-entropy over the pathologists who labelled it.
    - Tying every pathologist to one output gives exactly soft-label training (`tests/test_per_pathologist_d52.py`). So
      `results/soft/*_supervised_soft` is the matched baseline: same patches, schedule, seed and batch order.
  - Prediction, using no reader information about the test patch: the mean of the pathologists' predicted G4/5
    probabilities, over the pathologists with at least one labelled vote. Each pathologist's prediction is saved too
    (`preds_readers_test.csv`).
  - Identities: `linked` (as recorded) or `permuted` (votes reassigned within each patch among its readers, redrawn per
    seed: vote_seed = seed, so 5 different shuffles per fold). Shuffling keeps every patch's vote count, so it changes
    only what the per-pathologist parameters can learn.
  - Runs: folds 0–2 × seeds 0–4 × {heads, bias} × {linked, permuted} = 60 runs, ordered by seed so that a stopped batch
    leaves complete seeds.
  - Metrics, on the non-tie test patches of each fold's held-out slides; test votes are used for evaluation only:
    - BA: balanced accuracy against the majority label.
    - SB: soft Brier against the G4/5 vote share.
    - RLL (per-reader log loss): binary cross-entropy of each pathologist's predicted vote against that pathologist's
      actual test vote, over all (patch, pathologist) pairs with a vote. Shared-output models predict the same
      probability for every pathologist.
  - Rules, fixed now, paired by fold and seed (15 pairs):
    - BA PASS: mean ≥ +1.0 point, higher in ≥ 12/15 pairs, and fold means positive in ≥ 2/3 folds (the pilot's
      standard).
    - SB BETTER: mean ≤ −0.010 and lower in ≥ 12/15 (as D51).
    - RLL BETTER: lower in ≥ 12/15 pairs and in all 3 fold means.
  - Readings:
    1. Reader models vs soft-label training: `rh_heads_linked` and `rh_bias_linked` − `supervised_soft` (BA, SB);
       `rh_heads_linked` − `supervised` (hard labels) as secondary.
    2. Does identity matter: `rh_heads_linked` − `rh_heads_permuted` and `rh_bias_linked` − `rh_bias_permuted`.
       Linkage helps diagnosis only with a BA PASS. It helps predict individual pathologists only with RLL BETTER.
    3. Extra capacity alone: `rh_*_permuted` − `supervised_soft`.
    4. Descriptive: the learned per-pathologist biases of the `bias` models. Expected before running: with real
       identities Map1 (r1) gets the largest G4/5 bias; with shuffled identities the biases move together.
  - Secondary: accuracy, accuracy on split-vote and unanimous patches, AUROC, Brier, RLL by pathologist.
  - Caveats: 15 pairs share 3 test-slide sets. Label set `labels_benign-drop` with the vote-filtered pool (D11)
    (the pool is not used here). 12 judged comparisons.
  - Runtime: 60 runs at about 150 s (as `supervised_soft` on Gleason, 144 s), about 2.5 h, peak GPU about 2.4 GB.
- **D53 FixMatch baseline with our backbone on MHIST (user go-ahead 2026-11-10, item 4; recorded before running).**
  Batch 20, `results/mhist_fixmatch/`, part `fixmatch`. Code: `hsrl/fixmatch.py` (`method=fixmatch`),
  `configs/fixmatch_mhist.yaml`. Readings: `analysis/fixmatch_check.py` → `results/mhist_fixmatch_summary/verdict.md`.
  - Why: the paper's FixMatch row (70.5% accuracy on MHIST) is copied from Path-CLIP, with a ResNet-50 on the
    official test set (2026-11-10 review). There is no semi-supervised baseline with our backbone, data and evaluation.
  - Method (Sohn et al. 2020), from ImageNet weights, f + h trained together (g unused):
    - Each step: 32 labelled images with our standard training augmentation, cross-entropy to the hard majority labels
      (as FixMatch). Plus mu × 32 pool images, each seen twice:
      - a weak view (our training augmentation): pseudo-label = arg max of the model's prediction, no gradient;
      - a strong view (weak + RandAugment, 2 operations at magnitude 10, + random erasing on every view, scale
        0.02–0.25, the Cutout analogue).
    - Loss = CE(labelled) + λ_u · mean over the pool batch of [max prob ≥ τ] · CE(strong view, pseudo-label), with
      τ = 0.95 and λ_u = 1 (FixMatch defaults).
    - AdamW, constant lr 1e-4, weight decay 1e-4 (as our supervised baseline). No EMA model. The model after the last
      step is evaluated (A2.12). bf16 autocast.
  - Settings that depend on this machine, fixed by a rule before any real run:
    - mu = 2 if a 60-step smoke run on draw 0 peaks at ≤ 6.5 GB of GPU memory, else 1. The FixMatch default of 7 does not
      fit in 8 GB.
    - steps = the largest multiple of 100 that keeps a run at ≤ 15 min at the smoke run's speed, capped at 2,000.
    - The smoke run is a timing check only: its test score is not read. The values are entered below before the batch
      starts.
  - Runs: draws 0–9 (seed = draw), 10 runs.
  - Metric BA (primary), then accuracy and macro F1 as in the paper's Table 2, and SB. Rule as D46–D51: mean ≥ +1.0
    and higher in ≥ 8/10 draws.
  - Readings:
    1. Does FixMatch with our backbone beat supervised training: `fixmatch` − `supervised` and − `supervised_soft`.
    2. Does HSRL beat FixMatch, as the paper's Table 2 claims: `hsrl` − `fixmatch` and `hsrl_soft` − `fixmatch`.
    3. Pseudo-votes (D51) vs FixMatch: `pv_all` − `fixmatch` and `supsoft_pv_all` − `fixmatch`.
    - Secondary: the share of pool images above τ and their SSA share during training.
  - Caveats: hyperparameters are FixMatch's defaults or ours, not tuned for this data. The step budget is limited by
    time. FixMatch normally runs far longer (2^20 steps on CIFAR); a weak result can partly be under-training.
- **D54 Frozen pathology foundation-model features on 100 MHIST draws (EXPLORATORY PILOT; user go-ahead 2026-11-10,
  item 2; recorded before running).** Part `fm_pilot`. Configs `configs/pilot_fm_mhist.yaml` (Phikon) and
  `configs/pilot_in_mhist_d100.yaml` (ImageNet reference). Code: `hsrl/pilot_frozen.py` with the new
  `features_model` option. Readings: each pilot's `report.md` and `analysis/foundation_model_pilot_check.py` →
  `results/foundation_model_pilot_summary/verdict.md`.
  - Why:
    - The counts-only interval loss passed its pilot criterion on frozen ImageNet features (§12.7), not on fine-tuned
      features (§12.9).
    - A frozen pathology model gives strong features without fine-tuning.
    - The heads train in seconds, so 100 draws can show effects of about one point.
  - Features: Phikon (Owkin; iBOT ViT-B/16 trained on TCGA), timm port `1aurent/vit_base_patch16_224.owkin_pancancer`:
    - pooled CLS features with the model's own eval preprocessing;
    - downloaded without an access request, research licence;
    - the gated models (UNI, Virchow2, H-optimus, Prov-GigaPath) need the user's Hugging Face login and are not used.
    - Reference: the D40 ImageNet EfficientNet-B2 feature cache.
  - Draws: 100 labelled draws, built by `data/mhist_prepare.py --out data/processed/mhist_d100 --draws 100
    --labelled-fracs 0.10`. Draw k is seeded only by k, so draws 0–9 are byte-identical to the main draws (checked
    2026-11-11). One seed per draw.
  - Methods, head, probe and tuples exactly as the D40 pilot: probe_hard, probe_soft, hsrl_t13, interval_counts_only,
    worstcase_counts_only.
  - Criterion, the D40 standard scaled to 100 draws (12/15 = 80%): an interval loss succeeds if it is ≥ +1 point on
    balanced or split-vote accuracy over the best baseline in ≥ 80/100 draws.
  - Also reported (not judged): Phikon − ImageNet for every head, and every head vs both probes, with 95% intervals over
    the 100 draws.
  - Exploratory, as D40; it does not by itself justify a change to full HSRL.
  - Runtime: feature extraction about 2–3 min (including a 350 MB download), then about 17 min per pilot. About 40 min
    in total.
- **Order of the next runs (2026-11-11):** `votes` → `votes_retry` → `readers` → `fm_pilot` → `fixmatch` →
  `retry_all`. The last pass reruns any failed run of every part and refreshes the verdicts. About 5.7 h after Batch 18.
  Everything is resumable: `results/STOP` stops after the current run, and `python -I scripts/run_queue.py --only next`
  continues.
- **Amendments and values fixed before the runs (2026-11-11 01:00–01:20, queue paused for GPU smoke runs; no result
  of D52–D54 was read):**
  - D52 amendment: in the `bias` model the 12 per-pathologist scalars (scale and bias) get their own learning rate,
    1e-2 (`reader_heads.lr_reader`). The backbone and the shared output keep the baseline's 1e-4.
    - Why: AdamW moves a parameter by at most about lr per step. At 1e-4 a scalar moves about 0.05 over a whole run.
      In a 3-epoch GPU smoke run the biases had moved only 0.001–0.004, so the model could not have learned a reader's
      offset.
    - With 1e-2 the same smoke run moved them by 0.05–0.37.
    - The `heads` model is unchanged and stays matched to the baseline: its per-pathologist weights can absorb offsets.
  - D52 runtime: about 165 s per run (3 s per epoch plus start-up), so 60 runs take about 2.75 h.
  - D53 values, by the pre-registered rule, from 60-step smoke runs on draw 0 (test scores not read):
    - mu = 2 peaked at 6.52 GB, over the 6.5 GB limit, so mu = 1 (peak 4.44 GB). The labelled and unlabelled batches
      are both 32 images.
    - Speed at mu = 1: 0.45 s per step after warm-up, plus about 68 s of fixed time. So steps = 1,800, about 14.6 min
      per run and 2.4 h for 10 runs.
    - 1,800 steps are about 265 passes over the 218 labelled images and 33 over the 1,739 pool images.
  - D54: the Phikon cache was built (3,152 × 768, CLS token, ImageNet normalisation, 224 px with no crop; 19 s). It is
    loaded in-process, because on Windows the worker processes could not start. A one-draw smoke run of the pilot
    took 11 s, so each 100-draw pilot takes about 18 min.
  - Remaining time after Batch 18: about 2.75 + 0.6 + 2.4 h, roughly 5.8 h.
- **Outcome of D51–D54 (2026-11-11):** the queue ran 01:16–10:01. All 160 training runs and both pilots completed; one
  early run was redone (see the D51 incident). The readings are in REPORT §12.17–12.21.
  - Every new run's saved predictions re-score to within 0.00005 of its `metrics.json`. The headline differences were
    recomputed by a second script.
  - Diagnostic after D54 (not pre-registered, for the report's caveat only): a standardised logistic probe on all
    training labels gives Phikon 79.7 and ImageNet features 79.3 balanced accuracy. The pilot's 10% gap is therefore
    reported as confounded by feature scale (raw SD 1.75 against 0.34).
- **D55: the plan on the paper-like MHIST protocol, and the plan's open Gleason items (user go-ahead 2026-11-13:
  "queue the 1 to 3, dont start the run now, just prepapre the code and stuff"; recorded before running).** Parts
  `paperlike`, `linkage5`, `gleason_drop` (then `plan_paperlike_gleason_retry`) of `scripts/run_queue.py --only plan_paperlike_gleason`; log
  `results/logs/queue_plan_paperlike_gleason.log`. Readings: `analysis/plan_paperlike_gleason_check.py` → `results/plan_paperlike_gleason_summary/verdict.md`.
  Tests: `tests/test_plan_paperlike_gleason_d55.py`. Prepared only: the queue starts when the user says so.
  - Why: the professor set the paper's 86.18% (HSRL, MHIST, 10% labelled) as the baseline to beat (2026-11-12). Our
    plan results so far are on the official split (our protocol), where HSRL itself scores 77.6% accuracy. D48's
    closest paper-like protocol (random split, 10% of all images labelled, `labels_p10allrs`) gives HSRL 83.8%. Two
    plan items on Gleason, the only dataset with real reader links, are still open: the linkage test has 2 of the 5
    seeds the plan asks for, and removing the contradicted constraints (plan §6) was run on MHIST only (D49).
  - Part `paperlike` (MHIST, `labels_p10allrs`, draws 0–4, seed = draw, `results/mhist_paperlike/`):
    - `supported_rs`, `interval_rs`: D45's losses, settings as D45 (soft Stage II, τ = 0.85).
    - `hsrl_soft_rs`: the matched baseline; reuses the Stage I of `results/mhist_paperproto/*_hsrl_rs` (same draw, seed
      and Stage I settings; that run's per-epoch test log ran in Stages II–III only, so its Stage I is unaffected).
    - `supervised_soft_rs`: soft-label supervised reference. `fixmatch_rs`: D53's FixMatch, unchanged
      (`configs/fixmatch_mhist.yaml`: 1,800 steps, mu = 1).
    - References already run: `hsrl_rs` (paper settings, 83.8% accuracy) and `supervised_rs` (83.9%).
    - Each draw has its own random-split test set (977 images). Votes of labelled training images only; the pool
      excludes the test images (not the transductive `_tr` variant).
  - Part `linkage5` (`results/gleason_ext/`): Batch 11's `supported_{linked,permuted,counts}` for seeds 2–4 × folds 0–2,
    settings identical to seeds 0–1 (checked by the test). With seeds 0–1, 15 pairs per comparison.
  - Part `gleason_drop` (`results/gleason_drop/`, folds 0–2 × seeds 0–4, linked votes, soft Stage II):
    - `drop_contradicted_linked`: D49's `drop_contradicted` with linked votes: every HSRL hinge except those whose
      ordering the votes prove false. With linked votes this is mostly term 2 (census §4.1: 28% of mined term-2
      tuples linked-violated) and about 2% of terms 1 and 3 (a GPU smoke run kept 81% of term-2 and 98% of term-3
      hinges).
    - `drop_random_linked`: the same number of hinges per term and batch dropped at random (D49's control).
  - Reading, fixed now. Primary metric balanced accuracy unless stated.
    - A (5 draws, rule as D45): mean ≥ +1.0 and higher in ≥ 4/5 draws, judged on BA and on accuracy (the paper's
      metric) separately.
      1. Does the plan's gain survive the paper-like protocol: `supported_rs` and `interval_rs` − `hsrl_soft_rs`.
      2. Plan vs HSRL at paper settings (the "plan alone, +1 over HSRL" question): − `hsrl_rs`.
      3. Plan vs supervised soft labels: − `supervised_soft_rs`.
      4. FixMatch: `fixmatch_rs` − `hsrl_rs` and − `supervised_rs`.
      - Mean accuracy against 86.18 is reported descriptively only: the paper's test set is unknown.
    - B (15 pairs):
      1. Linkage matters if `supported_linked` − `supported_permuted` has mean ≥ +1.0, higher in ≥ 12/15 pairs and in
         all 3 fold means (D45's rule scaled to 15 runs). If not, and the 95% CI lies inside ±1.0, it is reported as "no
         linkage effect of 1 point or more". Same for linked − counts and permuted − counts.
      2. `supported_*` − `hsrl_soft` (Batch 3): mean ≥ +1.0, ≥ 12/15 pairs, ≥ 2/3 fold means (D52's Gleason rule).
         This replaces the 6-run reading (+2.3, 6/6).
    - C (15 pairs, plan §6, as D49 rule 4): primary = pseudo-label precision at 70% coverage of the unlabelled pool
      (hidden labels, diagnostics only). `drop_contradicted_linked` is credited only if it beats both `hsrl_soft`
      and `drop_random_linked` by mean ≥ +1.0, ≥ 12/15 pairs, ≥ 2/3 fold means. BA by the same rule alongside;
      − `supported_linked` reported.
    - Caveats: about 16 judged comparisons; the MHIST paper-like part has 5 draws, so only effects of about 1–2
      points are detectable. The random-split protocol is our best guess at the paper's, not confirmed (the professor
      has been asked for the authors' split).
  - Runtime (RTX 5050; settings as Batches 10–20, peak ≤ 4.5 GB of 8). Part `paperlike` about 2.9 h: per draw
    `hsrl_soft_rs` ~170 s, `supported_rs` / `interval_rs` ~290 s each (D48's comparable runs: 275 s), supervised
    ~100 s; `fixmatch_rs` ~1,250 s each with the thermal guard (A9: the CPU reaches 85°C under FixMatch). Part
    `linkage5` about 3.3 h (27 × ~440 s, Batch 11). Part `gleason_drop` about 3.75 h (30 × ~450 s). Total about 10 h.
    Parts run in this order, so a shorter window still leaves complete parts; `--stop-after HH:MM` or `results/STOP`
    stops cleanly and the same command resumes.
- **D56: the plan's §4 and §7 items still open on Gleason (user 2026-11-18: "until we get the author split and
  gpu access, is there anything we should run now?? write the script for the same, just do not run anything yet";
  recorded before running).** Parts `gleason_controls`, `gleason_baselines`, `gleason_interval`, `gleason_joint` (then
  `plan_gleason_baselines_retry`) of `scripts/run_queue.py --only plan_gleason_baselines`; `results/gleason_plan/`; log `results/logs/queue_plan_gleason_baselines.log`.
  Readings: `analysis/plan_gleason_baselines_check.py` → `results/plan_gleason_baselines_summary/verdict.md`. Tests: `tests/test_plan_gleason_baselines_d56.py`.
  Prepared only: the queue starts when the user says so.
  - Why: none of this depends on the authors' split or on a larger GPU. On Gleason (the only dataset with real reader
    links) the plan's comparison table has only HSRL, supported ordering (3 vote modes) and contradicted-constraint
    removal. Missing:
    - the matched controls of supported ordering (D45 rule 2). On MHIST the certificate beat random selection
      (+1.0, 8/10) but not confidence filtering, so whether its Gleason gain (+1.5, D55) is the certificate or just
      "fewer hinges" is open;
    - the §7 baselines: agreement weighting and InML (D49 part 1);
    - the interval loss in full HSRL (only the frozen-feature pilot ran on Gleason);
    - joint vs independent worst case (§4).
  - Common settings: folds 0–2 × seeds 0–4 (15 pairs), soft Stage II, τ = 0.85, everything else as Batch 11's
    `supported_linked` (checked by the test). Nothing is tuned. Votes of labelled training patches only (LEAKAGE RULE).
  - Runs (all new names, 105):
    - `supported_random_linked`, `supported_conf_linked` (D45's controls; same number of hinges per term and batch
      as the certificate, chosen at random / from the most extreme votes). Linked votes, so they are matched to
      `supported_linked`, the plan's primary Gleason setting. Not matched to `supported_counts` on purpose: it scored
      highest in D55, so matching controls to it would favour the certificate (winner's curse). The certificate
      keeps almost the same hinges in every vote mode (REPORT §12.12: term 1 92–93%, term 2 35–38%).
    - `agree_weighted`, `inml`: D49's definitions. They use only q, which is the same in every vote mode.
    - `interval_linked`: D45's interval loss with linked bounds (observed shared-reader agreement where ≥ 3 readers
      are shared, else counts bounds).
    - `worstcase_counts`, `joint_relax_counts`: counts only, because the joint loss uses vote counts by construction,
      so its worst-case comparator must use the same information. The LP relaxation, because the exact model needs
      a common reader panel and Gleason patches have 3–6 readers (the code refuses exact here). D44 found joint =
      independent on 86–89% of Gleason tuples (gaps only where ≥ 3 of the 4 images are split votes), so a small
      effect is expected.
  - Reading, fixed now. BA primary, precision at 70% coverage secondary. Rule as D55: PASS = mean ≥ +1.0, higher in
    ≥ 12/15 pairs and in ≥ 2/3 fold means; WORSE = mean ≤ −1.0 with ≤ 3/15 higher.
    1. Certificate: credited only if `supported_linked` beats both controls.
    2. Baselines: `agree_weighted` and `inml` − `hsrl_soft` are judged. `supported_linked` is credited "beyond the §7
       baselines" only if it beats both. `supported_counts` vs both is reported, not judged.
    3. Interval: `interval_linked` − `hsrl_soft` judged, and "beyond the baselines" as in 2. − `supported_linked`
       reported.
    4. Joint compatibility matters only if `joint_relax_counts` − `worstcase_counts` passes.
    - About 12 judged BA comparisons plus their precision rows. At roughly 1% false passes each (D46), about 0.1–0.2
      false passes are expected.
  - Runtime (RTX 5050, settings as D55, peak ≈ 2.4 GB of 8; thermal guard off since 2026-11-14): D55's
    Gleason runs took 415 s on average (369–498 s). The joint relaxation adds a small CPU solve per tuple; on MHIST it
    was no slower than the other losses (213 s against 233 s). Estimate per part: controls 3.5 h, baselines 3.5 h,
    interval 1.7 h, joint about 3.7 h. Total about 12.4 h for 105 runs. Parts run in this order, so a shorter night
    still leaves complete parts; `--stop-after HH:MM` or `results/STOP` stops cleanly and the same command resumes.
- **D57 ADDITIONAL EXPERIMENT, kept separate from the extension plan: FixMatch+ on MHIST (user 2026-11-27: "we can
  implement fixmatch till then, but as an additional experiment, keep the prograss till now separate, and write the
  script for fixmatch run. do not run it until i say so"; recorded before running).** Parts `fmplus_select`,
  `fmplus_confirm` (then two retry parts) of `scripts/run_queue.py --only fixmatch_plus`; runs in
  `results/fixmatch_plus/`, readings in `results/fixmatch_plus_summary/` by `analysis/fixmatch_plus_check.py`; log
  `results/logs/queue_fixmatch_plus.log`; tests `tests/test_fixmatch_plus_d57.py`. Prepared only: the queue starts
  when the user says so.
  - Why: FixMatch at its default settings (D53) beat HSRL in 10/10 MHIST draws and came closest to the paper's
    86.18% on the paper-like protocol (85.4%, D55). It ran with a constant learning rate, the last-step weights,
    mu = 1 and 1,800 steps, and it predicts too little SSA (32% against 36.8%). This batch builds a stronger and still
    fair FixMatch on the laptop while the authors' split and GPU access are pending: the first step of the final
    presentation's Plan A. It reads none of the plan's results and changes none of its files, summaries or documents.
  - Code: three options in `hsrl/fixmatch.py`, all off by default, so D53's configs run the same code path and random
    stream (no generator or random call is added when they are off). `configs/fixmatch_mhist.yaml` is unchanged;
    `configs/fixmatch_plus_mhist.yaml` is D53's config with the options written out as off (checked by the test).
    - `ema_decay` 0.999: evaluate an exponential moving average of the weights (buffers copied), as the FixMatch
      paper does. Training is unchanged.
    - `schedule: cosine`: lr × cos(7πk / 16K), the FixMatch paper's decay, on our AdamW at lr 1e-4 (our optimiser
      for every run; FixMatch's SGD at 0.03 is not adopted).
    - `dist_align`: ReMixMatch distribution alignment of the weak-view probabilities, before the 0.95 threshold, to
      the mean vote share of the LABELLED images (LEAKAGE RULE: no unlabelled or test vote is used), running mean
      over 32 batches. Aimed at the SSA under-prediction.
    - Not changed: mu = 1 (D53: mu = 2 peaked at 6.52 GB), τ = 0.95, λ_u = 1, batch 32, hard labelled targets,
      augmentations. Vote targets and the other VoteMatch parts are not in this batch.
  - Candidates, cumulative: `fm_ema`, `fm_ema_cos`, `fm_ema_cos_da`, `fm_ema_cos_da_long` (3,600 steps). D53's own
    runs are the `fm_default` candidate.
  - Selection (part `fmplus_select`, official split, draws 0–4): mean validation balanced accuracy of each draw's
    validation split. Rule: the simplest candidate (order above, `fm_default` first) whose mean is within 0.25 points
    of the best. The selection reads only the `val` entry of each run's metrics.json, never test predictions
    (checked by the test). If `fm_default` is chosen, nothing further runs and D53 / D55 stand as the FixMatch results.
  - Confirmation (part `fmplus_confirm`): the chosen config on the held-out draws 5–9 (official split) and on the
    paper-like protocol (`labels_p10allrs`, draws 0–4). No further tuning.
  - Readings, fixed now:
    1. Primary: chosen − `fm_default` balanced accuracy on draws 5–9, which played no part in the choice. PASS =
       mean ≥ +1.0 and higher in ≥ 4/5. The 10-draw view (≥ +1.0 and ≥ 8/10) is reported but biased upwards,
       because draws 0–4 helped choose.
    2. Chosen − HSRL with soft Stage II, official split, 10 draws: reported.
    3. Paper-like protocol: chosen − D55's `fixmatch_rs`, accuracy and balanced accuracy, PASS = mean ≥ +1.0 and
       ≥ 4/5. Mean accuracy against 86.18 is descriptive only (the paper's test set is unknown).
    - Also reported: SD across draws, worst draw, soft Brier against the vote share, predicted SSA share.
  - Runtime (RTX 5050, thermal guard off): D53 / D55 FixMatch runs took 637–828 s of work and started about 11 min
    apart in the queue. The EMA update and the alignment cost little; 3,600 steps doubles the training. Part
    `fmplus_select`: 15 × ~11 min + 5 × ~22 min ≈ 4.6 h. Part `fmplus_confirm`: 10 × ~11 min ≈ 1.8 h (≈ 3.7 h if the
    long config wins; 0 if `fm_default` wins). Total about 6.5–8.5 h, one night. Peak GPU memory as D53 (4.4 GB) plus
    one model copy for the EMA. `--stop-after HH:MM` or `results/STOP` stops cleanly and the same command resumes.
  - Started 2026-11-27 22:48 on the user's word, with pause / resume / status files in `scripts/`
    (`pause_fixmatch_plus.bat` creates `results/STOP`: the current run finishes, then the queue stops).
  - Engineering fix, 23:04 (no effect on results): `f0s0_fm_ema` trained all 1,800 steps, then failed when evaluation
    started (Windows error 1455, commit limit). The 6 training DataLoader workers, about 2 GB of commit each, were
    still alive when the 4 evaluation workers started, with about 5 GB of commit free. `hsrl/fixmatch.py` now shuts
    the training workers down after the last step (`release_loaders`). Evaluation has its own loader and fixed
    transforms, so predictions do not depend on this. `f0s0_fm_ema_cos` was stopped one minute in, because it had
    started on the old code. Both are rerun by part `fmplus_select_retry`, about 25 min later than planned.
    (In the event they were rerun inside `fmplus_select` itself after the pause, since the queue re-lists unfinished
    runs on each start.)
  - Paused by the user 2026-11-28 01:03 (after `f1s1_fm_ema_cos_da_long`), resumed 02:45. Finished 09:58: 30/30 runs,
    no run lost. Numbers in `results/fixmatch_plus_summary/verdict.md`, checked against the per-draw CSVs.
  - **Outcome (ADDITIONAL EXPERIMENT; not a result of the extension plan; REPORT §15).**
    - Selection: `fm_ema_cos_da_long` (mean validation balanced accuracy 79.68; `fm_default` 79.03, `fm_ema` 78.30,
      `fm_ema_cos` 78.69, `fm_ema_cos_da` 78.99).
    - Reading 1 (primary), chosen − `fm_default` on held-out draws 5–9: +1.65 balanced accuracy, higher in 3/5,
      95% CI [−1.70, +5.00]. **Not passed.** 10-draw view +1.43, 7/10, not passed.
    - Reading 2, chosen − HSRL soft Stage II, 10 draws: +2.90, 8/10 (79.70 against 76.80). Passes the ≥ +1.0, ≥ 8/10
      standard.
    - Reading 3, paper-like protocol: chosen − D55 `fixmatch_rs` accuracy +1.04, 5/5 (86.43 against 85.38); balanced
      accuracy +2.00, 5/5. **Passed.** Against D48 `hsrl_rs`, accuracy +2.66, 5/5. Mean accuracy 86.43 against the
      paper's 86.18 is level (2/5 draws above; descriptive only).
    - Also: predicted SSA share 32.2% → 34.5% (official test 36.8%); soft Brier 0.119 → 0.109; about 23 min per run
      against 11 for D53.
    - So FixMatch+ is the strongest model we have on MHIST and beats HSRL on both protocols, but its gain over plain
      FixMatch is not established by the pre-registered primary test. It uses no plan loss and no votes beyond the
      labelled class mix.
- **D58 ADDITIONAL ANALYSIS, no training, kept separate from the extension plan: what the saved models give for free
  and where they fail (user 2026-12-03: "keep the script ready for 1 now, but do not run it until i say so"; recorded
  before running).** Script `analysis/posthoc_check.py`; tests `tests/test_posthoc_d58.py`. Outputs only in
  `results/posthoc/` (TTA predictions, one folder per run; never written into the original run folders) and
  `results/posthoc_summary/` (verdict.md, per_draw.csv, margin.csv, tta_identity_check.csv). PREPARED ONLY: it runs
  when the user says so.
  - Why: to show what the 75 models already trained give without any new training, and where all methods fail,
    before the final presentation.
  - Models (saved `model_final.pt`): official split, draws 0–9: FixMatch+ (D57 `fm_ema_cos_da_long`, EMA weights),
    FixMatch (D53), HSRL soft Stage II, HSRL (paper settings), supervised soft, interval Stage I (D45/D46).
    Paper-like protocol, draws 0–4: FixMatch+ (`_rs`), FixMatch (D55), HSRL (D48 `hsrl_rs`).
  - Step 1 (`--infer`, GPU, about 45–75 min): predictions on validation and test under 8 views (4 rotations × horizontal
    flip), averaged. The first view of the same pass is saved too, as the baseline for TTA: a CPU check showed bf16
    rounding alone moves HSRL probabilities by up to 0.03, so TTA is compared with the plain view of the same GPU
    pass, not with predictions made months earlier. The plain view is also checked against the saved predictions
    (`tta_identity_check.csv`). Refuses to start while another job holds `results/.queue.lock`.
  - Step 2 (default, CPU, about 1 min): readings.
    - Decision threshold: the one with the highest VALIDATION balanced accuracy (grid 0.05–0.95, ties → closest to
      0.5). Temperature: the one with the lowest validation log loss against validation majority labels. Both use the
      held-out validation split already used for model selection in D57. No test label or vote, and no vote of an
      unlabelled image, enters either choice (LEAKAGE RULE).
    - Ensemble, fixed now: mean probability of FixMatch+, FixMatch and HSRL soft trained on the same labelled draw.
    - P1 TTA − plain (same pass), FixMatch+, official split, balanced accuracy.
    - P2 validation threshold − threshold 0.5, FixMatch+.
    - P3 TTA + validation threshold − saved predictions, FixMatch+.
    - P4 ensemble − FixMatch+.
    - P5 paper-like protocol, FixMatch+ with TTA − plain (same pass), accuracy and balanced accuracy; mean accuracy
      against 86.18 is descriptive only.
    - PASS = mean ≥ +1.0 and higher in ≥ 8/10 draws (≥ 4/5 on the paper-like protocol), the project's usual rule.
      The other methods are reported, not judged.
    - D1 (descriptive): accuracy against the majority and mean confidence on test images grouped by how the 7
      pathologists split (7–0, 6–1, 5–2, 4–3). Test votes are used to group and score only.
    - D2 (descriptive): soft Brier against the test vote share before and after the validation temperature.
  - Nothing here is a result of the professor's plan, and none of its numbers enter plan tables (SEPARATION RULE).
  - Run 2026-12-07 03:35–04:01 on the user's go-ahead. 75/75 models; the plain view reproduces every saved prediction
    within 0.0015. Outcome (`results/posthoc_summary/verdict.md`, REPORT §16):
    - P1–P5 all **not passed** for FixMatch+: TTA +0.08 balanced accuracy (6/10), validation threshold −0.49,
      both −0.03, ensemble +0.29 (6/10); paper-like TTA +0.20 accuracy (2/5), mean 86.63% (3/5 draws above 86.18,
      descriptive). FixMatch+ is already insensitive to rotations and flips.
    - Descriptive: TTA helps the HSRL-type and supervised models more (hsrl_soft +1.6, supervised_soft +1.9,
      hsrl +1.0 balanced accuracy, means of 10 draws; not pre-registered, not judged).
    - D1: on images the pathologists split 4–3, FixMatch+ is right 61% of the time but 92% confident (7–0 images:
      91% right, 97% confident). Soft-label supervised training is 66% confident on 4–3 images.
    - D2: a temperature fitted on validation cuts FixMatch+'s soft Brier from 0.109 to 0.064 (T = 4.1), below
      soft-label supervised training (0.068). This changed how D59 is read (H2T below).
- **D59 ADDITIONAL EXPERIMENT, kept separate from the extension plan: VoteMatch on MHIST (user 2026-12-07: "run 1
  after this", i.e. after D58; recorded before running).** `scripts/run_queue.py --only votematch` (parts `votematch`,
  `votematch_retry`); runs in `results/votematch/`, readings in `results/votematch_summary/` by
  `analysis/votematch_check.py`; log `results/logs/queue_votematch.log`; tests `tests/test_votematch_d59.py`.
  - Why: FixMatch+ (D57) is our most accurate model, but FixMatch-type training makes the model confident on images
    the pathologists themselves disagree on (FixMatch's soft Brier 0.119 against 0.068 for soft-label supervised
    training). VoteMatch asks whether a model can keep FixMatch+'s accuracy while its confidence follows the
    pathologists' votes. This would be a method of our own, separate from the professor's plan.
  - Base: FixMatch+ exactly as chosen in D57 (`fm_ema_cos_da_long`: EMA 0.999 for evaluation, cosine decay,
    distribution alignment to the labelled vote share, 3,600 steps, mu = 1, τ = 0.95, λ_u = 1).
    `configs/votematch_mhist.yaml` is that config with the new option off (checked by the test).
  - Two versions, cumulative, each fixed in advance with no tuning:
    - `vm_soft`: labelled targets = the labelled images' vote share q (`fixmatch.targets=soft`, already in the code).
      Labelled votes only (LEAKAGE RULE).
    - `vm_full`: vm_soft + the unsure-image term (`fixmatch.uncertain_weight=1.0`, new in `hsrl/fixmatch.py`, off by
      default). Unlabelled images whose weak-view confidence is below τ, which FixMatch ignores, add
      KL(p_weak ‖ p_strong): the aligned weak-view distribution with no gradient and no sharpening as target for the
      strong view. The model learns to give the same, possibly unsure, answer on both views. No vote of an unlabelled
      image is used. Weight 1.0 = λ_u, chosen without looking at any result. This term is close to UDA's consistency
      loss without sharpening, restricted to the images below τ; the literature check must say so in any write-up.
  - Runs: official split, draws 0–9, seed = draw, 2 versions = 20 runs. Baseline: D57's own FixMatch+ runs
    (`results/fixmatch_plus/f{k}s{k}_fm_ema_cos_da_long`), same draws and seeds, so the comparison is paired.
  - Readings, fixed now (primary: vm_full − FixMatch+, 10 draws):
    - H1 non-inferiority: balanced accuracy mean ≥ −0.5.
    - H2 vote tracking: soft Brier against the test vote share mean ≤ −0.010 and lower in ≥ 8/10 draws.
    - The finding ("as accurate as FixMatch+, and its confidence follows the pathologists") holds when H1 and H2 hold.
    - H3 (bonus): balanced accuracy mean ≥ +1.0 and higher in ≥ 8/10.
    - H2T (added 2026-12-07 04:15, after D58's D2 and before any VoteMatch run had finished): the H2 rule applied
      after each run's own validation temperature (fitted on validation majority labels only), for VoteMatch and
      FixMatch+ alike. D58 showed that a free temperature already gives FixMatch+ a soft Brier of 0.064, so H2
      alone could pass for a reason a post-hoc fix also gives. The finding is reported with H2T beside it; only
      with H2T does VoteMatch follow the votes better than temperature-scaled FixMatch+.
    - Secondary: the same for vm_soft; vm_full − vm_soft (what the unsure-image term adds) and vm_full − HSRL soft,
      reported.
    - Descriptive: accuracy, AUROC of the model's uncertainty for flagging non-unanimous images, accuracy and mean
      confidence on 4–3 images, predicted SSA share, SD across draws, worst draw. Test votes only score.
  - Runtime: FixMatch+ runs took 1,413 s on average (D57). The KL term costs almost nothing, so 20 × about 24 min ≈
    8 h. Starts after D58 finishes, with a short GPU smoke run (20 steps, scratch folder) first. Pause:
    `scripts/pause_votematch.bat` (`results/STOP`, the current run finishes); immediate stop: `scripts/stop_now_votematch.bat`
    (kills the queue; the interrupted run is redone from its start); resume: `scripts/resume_votematch.bat`. Checked
    2026-12-07 before the start: no unfinished run folder anywhere in `results/`; the 3 runs that ever failed in a queue
    (fixmatch_plus f0s0_fm_ema, f0s0_fm_ema_cos; mhist_votes f0s0_pv_all) were redone and are complete.
  - Started 2026-12-07 04:06 (after a stop-now / resume test at 04:06–04:07). Engineering fix, 04:37 (no effect on
    results): the queue died at 04:35 when it printed the start of run 2, because the PowerShell session that had
    started it was closed (console handle invalid, OSError 22). Run 1 (`f0s0_vm_soft`) had finished and was kept.
    `scripts/run_queue.py` now drops the console and keeps writing the log file when this happens, and the resume
    scripts also send the console output to `results/logs/queue_<name>_stdout.log`. Resumed 04:37 with 19 runs.
    The laptop slept during run 16 (`f7s7_vm_full`); the processes were suspended, not killed, and the run continued
    on wake. No result is affected. Queue finished 14:43; 20/20 runs, no FAILED line; 10.5 h of training in total.
  - Outcome (`results/votematch_summary/verdict.md`, REPORT §17; the summary matches each run's own `metrics.json`
    within 0.005 points):
    - **Primary finding does not hold.** vm_full − FixMatch+: H1 **no** (balanced accuracy −2.76, higher in 3/10);
      H2 PASS (soft Brier −0.046, lower in 10/10); H2T no (+0.001, 5/10); H3 no.
    - Secondary, vm_soft − FixMatch+: H1 PASS (+1.79, 7/10, 95% interval [−0.80, +4.38]); H2 PASS (−0.045, 10/10);
      H2T no (−0.006, 8/10: the mean misses −0.010); H3 **no** (+1.79 but 7/10, 8 needed).
    - The unsure-image term (vm_full − vm_soft, reported): −4.55 balanced accuracy (2/10). It lowers the predicted SSA
      share from 34.2% to 29.0% and SSA recall from 74.0% to 63.1% (HP recall 89.0% → 90.8%).
    - Descriptive: vm_soft is the highest balanced accuracy on the official split of any 10%-label method in the
      project (81.5 ± 3.3; accuracy 83.5, higher than FixMatch+ in 8/10); vs HSRL soft +4.69 (9/10), vs FixMatch +3.23 (8/10),
      vs supervised soft +5.30 (9/10), none of these pre-registered. Mean confidence on 4–3 images: vm_soft 74.9%,
      vm_full 65.7%, FixMatch+ 91.8%.
    - Reading: training FixMatch+ on the labelled vote share is the promising part; it is not a pre-registered gain.
      Most of its better vote tracking is also available from a validation temperature on FixMatch+.
  - Nothing here is a result of the professor's plan (SEPARATION RULE); reported only under "Additional experiment".
- **D60 Post-hoc analyses for the final presentation (user 2026-12-11: "do these, properly and carefully, and update
  any other docs needed"; no training, no GPU). Chosen after every result was known, so exploratory: the
  pre-registered verdicts of D45–D59 stay the verdicts.**
  - Part A, the professor's plan only: `analysis/plan_forest.py` → `results/plan_forest_summary/` (`forest.csv`,
    `claims.csv`, `panel.csv`, `collapse_f0s0.csv`, `summary.json`, `report.md`); REPORT §18. It reads no FixMatch,
    FixMatch+ or VoteMatch file (SEPARATION RULE).
  - Part B, ADDITIONAL ANALYSIS, not part of the plan: `analysis/flagging_check.py` → `results/flagging_summary/`;
    REPORT §19; shown only on slides headed "Additional experiment".
  - Shared helpers in `analysis/posthoc_stats.py`; pictures by `analysis/presentation_figures.py` into `docs/figures/`
    (gitignored, because it holds MHIST and Gleason images that are not ours to redistribute); tests
    `tests/test_presentation_d60.py`; deck `docs/build_final_presentation.js` (23 slides).
  - Choices:
    - Sign test: exact two-sided binomial test on the signs of the paired differences (`scipy.stats.binomtest`,
      p = 0.5), zero differences dropped. It assumes nothing about the size or shape of the differences and counts
      the same thing as the pass rule's "higher in k of n". With 5 draws the smallest possible p is 0.0625. It is
      shown next to the pass rule; it does not replace it.
    - 95% intervals: paired t-intervals over draws or runs. They are optimistic, because the MHIST draws share one test
      set and the Gleason runs share 3 sets of test slides.
    - Forest plot: the plan's supported ordering and interval loss against "HSRL, soft Stage II", the plan's matched
      baseline (only Stage I differs). "HSRL, paper settings" is in `forest.csv` too. Settings and runs: MHIST
      official split, draws 0–9 (D45/D46 runs); paper-like protocol, draws 0–4 (D55); Gleason, 3 folds × 5 seeds
      (D55/D56).
    - Panel agreement (MHIST test set): for an image with k of 7 SSA votes, one pathologist is left out (an SSA voter
      with probability k/7) and the model is compared with the majority of the other six; a 3–3 tie counts 0.5.
      Averaged over images. The same rule applied to the left-out pathologist's own vote gives 78.125%, REPORT
      §12.17's 78.1%. This is agreement with pathologists, not with a true diagnosis.
    - Flag AUROC: the AUROC of −confidence (confidence = max(p, 1 − p)) for picking out the 4–3 images, or all
      non-unanimous images, among the test images. A temperature cannot change it, because confidence is monotone in
      |logit| for every T > 0; checked on FixMatch+ (largest change 1.9e-5 under T = 2, 4, 8, float rounding).
    - Example images (slide 16): draw-0 models; for each group (7–0 HP, 7–0 SSA, 4–3), among the images where both
      FixMatch+ and VoteMatch give the majority answer, the image closest to the group's mean pair of confidences.
      Typical by construction, not a best case.
    - Gleason core (slide 3): among the 36 cores graded by all six pathologists, the one with the most kept patches on
      which the pathologists split (slide 5, core 69: 60 patches). Maps are resized with nearest-neighbour; the mask
      values are checked to lie in {0, 1, 3, 4, 5, 6}.
    - Collapse curve (slide 8): `stage1_monitor.csv` spread ratio of Gleason fold 0 seed 0 for HSRL soft, supported
      ordering (linked) and the interval loss (linked); collapse < 0.1, escape > 0.5 (A3.3).
    - Summary CSVs are written with 6 decimals (changed from 4 on the same day, so that the deck and the reports round
      a tie such as 1.625 the same way, to 1.62; no number changed).
  - Outcome, part A (plan only):
    - Against the matched baseline all 6 estimates are positive (+0.37 to +1.48); only Gleason supported ordering
      has an interval above zero ([+0.34, +2.62]); no single comparison has p < 0.05.
    - Against HSRL with the paper's settings: MHIST official +3.09 (supported) and +3.23 (interval), both 10/10,
      p = 0.002; Gleason +0.38 and −0.06, because the soft Stage II the plan prescribes costs about a point there.
    - Sign tests on the deck's claims: supported − supervised soft on MHIST +1.62, 9/10, p = 0.021; supported (counts)
      − HSRL soft on Gleason +2.02, 12/15, p = 0.035; interval − HSRL paper settings, paper-like +1.77, 5/5, p = 0.062;
      pseudo-label precision on Gleason +2.47, 13/15, p = 0.007.
    - Panel agreement: HSRL 76.7, HSRL soft 76.6, supported 77.8, interval 78.2, supervised soft 77.7; a single
      pathologist 78.1. Interval − HSRL +1.47 (7/10, p = 0.34), within rerun noise.
  - Outcome, part B (additional, not the plan): VoteMatch (vm_soft) − FixMatch+: flag AUROC for 4–3 images 0.704 vs
    0.646 (10/10, p = 0.002), for all disputed images 0.686 vs 0.621 (9/10, p = 0.021); panel agreement 82.4 vs 80.7
    (8/10, p = 0.11). Soft-label supervised training also flags disputed images better than FixMatch+ (0.654 vs 0.621,
    9/10), so the ranking gain comes with training on vote shares, not with VoteMatch alone.
- **D61 ADDITIONAL EXPERIMENT, kept separate from the extension plan: VoteMatch (soft votes) on the paper-like MHIST
  protocol (user 2026-12-11: "write the script for these, do not run them until i say so"; recorded before running;
  started by the user 2026-12-12: "start the votematch run now, and after it is done, start the next peterson as
  well"; run 01:01–03:05 via `scripts/chain_d61_d62.py`).** `scripts/run_queue.py --only votematch_paperlike` (parts `votematch_paperlike`, `votematch_paperlike_retry`);
  runs `results/votematch/f{k}s{k}_vm_soft_rs`; readings `analysis/votematch_paperlike_check.py` →
  `results/votematch_paperlike_summary/`; log `results/logs/queue_votematch_paperlike.log`; tests `tests/test_votematch_paperlike_robustness_d61_d62.py`.
  - Why: FixMatch+ reaches 86.43% accuracy on the paper-like protocol (D57), level with the paper's 86.18%. On the
    official split, training it on vote shares (D59 vm_soft) gave +1.73 accuracy (8/10) and +1.79 balanced accuracy
    (7/10). If that gain carries over, VoteMatch would clear 86.18% by a visible margin; if not, it is reported as is.
  - Runs: D59's `vm_soft` (FixMatch+ as chosen in D57 + `fixmatch.targets=soft`; the unsure-image term stays off) with
    `data.labelled_pct=10allrs` (D48's random split, 10% of all images labelled), draws 0–4, seed = draw: 5 runs,
    about 21–30 min each (D57's paper-like runs took 21–25 min; D59's vm_soft runs 22–30 min), about 2–2.5 h.
    Baseline: D57's own paper-like FixMatch+ runs (`results/fixmatch_plus/f{k}s{k}_fm_ema_cos_da_long_rs`). The
    resolved configs differ only in `fixmatch.targets` (soft vs hard), `fixmatch.uncertain_weight` (0.0, i.e. off; the
    key did not exist in D57), `run_name` and `results_root` (checked by the test).
  - Labelled votes only (LEAKAGE RULE): the soft targets are the labelled images' vote shares; unlabelled and test
    votes are not read in training.
  - Readings, fixed now (vm_soft_rs − fixmatch_plus_rs, 5 paired draws):
    - V1 (primary) accuracy (the paper's metric): mean ≥ +1.0 and higher in ≥ 4/5.
    - V2 balanced accuracy: the same rule.
    - V3 the paper's 86.18% (descriptive; the paper's test set is not ours): "clearly above" only if mean accuracy
      ≥ 87.18 and ≥ 4/5 draws above 86.18; "level with" if within 1.0 point; otherwise "above" / "below".
    - Descriptive: soft Brier against the test vote share, accuracy and confidence on 4–3 images, AUROC for flagging
      4–3 images, predicted SSA share, FixMatch (D55) and HSRL with the paper's settings (D48) on the same draws, exact
      two-sided sign-test p everywhere (with 5 draws the smallest possible p is 0.0625, so V1 can pass without p < 0.05).
  - Reported only as an additional experiment (SEPARATION RULE), never in plan tables or plan verdicts.
  - Outcome (REPORT §20): 5/5 runs, the full 3,600 steps each; the summary matches every run's `metrics.json`
    exactly. VoteMatch 85.92% accuracy (84.65–87.92) against FixMatch+ 86.43%.
    - V1: no, −0.51 [−1.52, +0.49], higher in 1/5 (one tie), p = 0.63. V2: no, −1.06, 2/5.
    - V3: level with the paper's 86.18% (2/5 draws above).
    - Descriptive, all 5/5 (p = 0.0625): soft Brier −0.034; confidence on 4–3 images 74.8% vs 93.3%; flag AUROC for
      4–3 images 0.749 vs 0.689. Against HSRL with the paper's settings +2.15 accuracy, 5/5.
    - So the official-split accuracy gain (D59) does not carry over; the calibration and flagging gains do.
- **D62 ADDITIONAL ANALYSIS, no training, kept separate from the extension plan: robustness to synthetic image shifts,
  a Peterson-style test (user 2026-12-11: "write the script for these, do not run them until i say so"; recorded
  before running; started by the user 2026-12-12 after D61 in the same chain; run 03:06–03:19).** `analysis/robustness_check.py` (`--examples`, `--infer`, readings);
  predictions `results/robustness/` (gitignored: it holds a cache of corrupted MHIST test images and example images),
  readings `results/robustness_summary/`; tests `tests/test_votematch_paperlike_robustness_d61_d62.py`.
  - Why: Peterson et al. (ICCV 2019) report that training on the human vote distribution makes models more robust under
    distribution shift. We cited them but never tested that part.
  - Caveat fixed in advance: the shifts are synthetic changes of the test images. They are not images from another
    hospital or scanner (the plan itself warns about this) and every write-up must say so.
  - Models: the saved final models of the official split, draws 0–9: vm_soft, vm_full, fixmatch_plus, fixmatch,
    supervised_soft, supervised, hsrl_soft, hsrl (80 models; no plan loss). Inference only, each model's own precision
    (bf16); the clean condition must reproduce the saved predictions (checked and reported, as in D58).
  - Conditions (977 test images each): clean, plus three families at three levels, built once and shared by every
    model (fixed random draws per image and family; the three levels scale the same draws, so a higher level is the
    same change, larger):
    - stain: HED colour deconvolution (Ruifrok & Johnston 2001, the matrix scikit-image uses; implemented in numpy,
      without the clipping at 0 so that the round trip is exact); per stain channel c → (1 + s·u1)·c + s·u2·mean(c),
      u ~ U(−1, 1); s = 0.10 / 0.25 / 0.50.
    - colour: brightness, contrast and saturation factors 1 + b·u and a hue shift h·u, in a random order;
      (b, h) = (0.20, 0.05) / (0.35, 0.10) / (0.50, 0.15). Training already used colour jitter up to 0.2 / 0.05, so
      level 1 is at the edge of what the models saw and levels 2–3 go beyond it.
    - blur: Gaussian, σ = 0.5 / 1.0 / 2.0 px at 224 px.
    - How the levels were set: by eye on 3 training images (`--examples`), before any model was run. A first blur
      ladder (σ = 0.75 / 1.5 / 3.0) was dropped because σ = 3 erased the tissue structure; the first version also drew
      new random values per level, which the test showed could make level 1 stronger than level 3 on an image.
  - Readings, fixed now (paired over the 10 draws; shifted = mean over the 9 shifted conditions):
    - Primary pair vm_soft − fixmatch_plus (same FixMatch+ recipe, only the labelled targets differ).
      - R1 robustness: drop = clean BA − shifted BA; difference ≤ −1.0 and a smaller drop in ≥ 8/10 draws.
      - R2 shifted BA: ≥ +1.0 and higher in ≥ 8/10.
      - R3 shifted NLL (cross-entropy against the majority label, Peterson's measure): lower in ≥ 8/10.
    - Secondary pairs, same rules: supervised_soft − supervised and hsrl_soft − hsrl (soft vs hard targets within one
      method).
    - Peterson's claim counts as supported on these synthetic shifts only if the primary pair passes R1 or R3 AND at
      least one secondary pair moves the same way (mean of the same sign on that reading).
    - Descriptive: every method and condition (BA, accuracy, NLL, soft Brier against the clean vote share, mean
      confidence); exact two-sided sign-test p for every paired reading.
  - Cost: about 30–40 min on the GPU (80 models × 10 conditions × 977 images; D58 did 75 models × 8 views × 1,195
    images in about 26 min), plus about 1–2 min to build the image cache (about 1.5 GB on disk).
  - LEAKAGE RULE: nothing is trained or chosen; test labels and votes are read only to score.
  - Outcome (REPORT §21): 80/80 models × 10 conditions. The clean condition reproduces the saved results (largest
    balanced-accuracy change for one model 0.55 points; at most 5 of 977 predictions change per model; bf16).
    - Primary pair vm_soft − fixmatch_plus: R1 no (+0.05, 5/10), R2 no (+1.79, 6/10), R3 PASS (NLL −0.36, 10/10,
      p = 0.002). Secondary: supervised soft − hard R3 PASS (−0.29, 10/10); HSRL soft − hard R2 PASS (+2.19, 10/10)
      and R3 PASS (−0.11, 9/10). Verdict by the rule: supported on these synthetic shifts, through NLL only.
    - Added after the result (descriptive, in the verdict file): the NLL gap is already there on clean images (−0.32,
      −0.25, −0.04) and widens a little under shift (−0.36, −0.29, −0.11). So soft targets keep their calibration
      advantage under shift; they do not lose less accuracy (R1 no in all three pairs).
    - Stain and colour shifts cost at most 4.5 points of balanced accuracy; blur at σ = 1 and 2 px costs 14–26 points
      for every method, and no model's confidence falls with it.
    - A small wording fix after the run: the verdict line said "on these synthetic shifts" twice. No rule or number
      changed.
- **A9 Thermal-aware execution (engineering only; user request 2026-11-11: "thermal management should be such that
  there is no difference in the functioning of the code, or no change in parameters and it should give the same
  results").** Code: `hsrl/thermal.py`, settings `configs/thermal.yaml`, tests `tests/test_thermal.py`.
  - Why: the user puts hardware longevity first and wants GPU and CPU below 80°C.
    - Before the change (2026-11-11), the GPU ran at 49–57°C, 25–50 W of an allowed 115 W, with no throttle reason
      active.
    - The CPU's Windows thermal zone (`\_TZ.THRM`, the only CPU sensor readable without administrator rights) swung
      between 65°C and 81°C at 14–40% load. At idle it reads 56–65°C.
  - What it does. Every action is a pause; nothing else changes:
    - A background thread reads the GPU through NVML (`nvidia-ml-py`; fallback `nvidia-smi`) every 2 s, and the CPU
      thermal zone through the Windows PDH counter API every 5 s. CPU decisions use the median of the last 3
      readings.
    - Each training step and prediction batch calls `ThermalGuard.step()`, which only reads cached values:
      - below the limit, nothing happens: no gradual slowdown and no GPU limit;
      - at the limit (GPU 80°C, CPU 85°C), it waits at the step boundary until the device is 5°C below it (GPU 75°C,
        CPU 80°C), then resumes automatically;
      - at 85°C on the GPU or 95°C on the CPU, it also creates `results/STOP`, so the queue stops after the run;
      - user setting, 2026-11-11: "you dont need to limit the gpu usage, just do throttling when it actually reached
        80 degrees, and for cpu, 85 degrees, so that the tasks dont slow down". It replaces a first version that
        paced from 75°C and resumed at 70°C. Gradual pacing still exists as an option (`pacing.max_pause`, now 0).
    - `scripts/run_queue.py` adds:
      - a start gate before every job (GPU at or below 75°C and CPU at or below 80°C, the resume points);
      - a continuous log, `results/logs/thermal_queue.csv`;
      - a lock (`results/.queue.lock`), so two queues can never share the GPU;
      - a backstop that suspends a job's process tree if a device stays at its limit for 30 s (for code without
        step hooks), and resumes it at the resume point.
    - PyTorch's cached GPU memory is released between stages and during cooldowns. No tensor in use is touched.
    - Logs: `<run>/thermal_log.csv` (GPU temperature, utilisation, VRAM used, PyTorch allocated/reserved, power,
      clock, clock-event reasons, CPU temperature and load, state, action, pause), and a `thermal` summary in
      `metrics.json` (peaks, paced and cooldown seconds, events).
    - Missing sensors are reported once, and that device is left out of decisions. `enabled: false` turns everything
      into no-ops.
  - What it deliberately does not do, because each would change results:
    - change any batch size, including prediction batches (the numbers are the same in theory, but cuDNN picks
      kernels per batch shape, so the last bits can differ);
    - change the number of data-loader workers (each worker has its own augmentation random stream);
    - change precision (bf16 autocast is already used for every GPU forward and backward pass, with fp32 losses;
      fp16, TF32 or cuDNN autotuning would change numbers);
    - change learning rates, epochs or seeds.
  - GPU power limit: the optional `gpu_power_limit_w` is clamped to the driver's own min/max and to the current limit.
    On this laptop NVML reports power-limit control as "Not Supported" (also its constraints query), so it is off
    and would only be logged. Firmware profiles (MSI Center) are the manufacturer's route.
  - Dependencies added to `.venv`: `nvidia-ml-py` (NVIDIA's NVML binding) and `psutil`. Without them it falls back as
    above.
  - Checkpointing is unchanged: finished runs are skipped, `results/STOP` pauses the queue, and a killed run is
    redone. Thermal waits happen inside a run and interrupt nothing.
  - Verification (2026-11-11), scripts in the session scratchpad (`thermal_regression.py`):
    - Six existing runs were rerun on the new code with throttling forced on: GPU target lowered to 30°C, so almost
      every step was paced, plus forced cooldowns at steps 5, 40 and 120, plus any real cooldowns. The runs were
      `mhist/f0s0_hsrl` (Stage I trained), `mhist/f0s0_hsrl_soft`, `mhist_votes/f0s0_pv_all`,
      `soft/f0s0_supervised_soft`, `gleason_readers/f0s0_rh_bias_linked` and `mhist_fixmatch/f0s0_fixmatch`.
    - Every compared output is byte-identical to the file the old code produced: Stage I tuples, collapse monitor and
      model weights, Stage II/III predictions, pseudo-labels, embeddings, supervised, reader and FixMatch predictions.
    - The D40 frozen-feature pilot, rerun with forced throttling, gives identical per-run and prediction files.
  - Observed during these reruns:
    - The GPU never exceeded 70°C (VRAM at most 5.3 GB).
    - The CPU thermal zone stayed at or below 83°C (smoothed) in the HSRL-type runs, so the user's 85°C limit would not
      have paused them at all.
    - FixMatch, whose strong augmentation is CPU-heavy, drove the CPU zone to 91°C smoothed (raw up to 93°C; 36% of
      readings at or above 85°C) at about 31% load. With the 85/80°C setting the guard paused it 42 times, for about
      10 s each. The run took 1,248 s against 687 s without the guard.
  - Logging fix: NVML returns impossible power readings (785–2,000 W) in deep GPU idle states, in 1.5% of samples. These
    are now logged as missing. Power is never used for decisions.
