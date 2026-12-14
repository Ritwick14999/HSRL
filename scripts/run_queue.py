"""Resumable job queue for the main grid, the deviation experiments and the post-processing.

- A run counts as done when <results_root>/<run_name>/metrics.json exists; done runs are skipped.
- A run directory without metrics.json is incomplete and is re-run from scratch (overwrite=true).
- Order: pre jobs (pre_jobs), then training jobs, then post jobs (post_jobs). Pre/post jobs are skipped once their
  done marker exists (jobs without a marker always rerun; they are cheap summaries).
- Pause gracefully: create an empty file results/STOP. The runner finishes the current job, deletes the file and exits.
  Rerun this script to continue where it stopped.
- Progress: results/queue_status.csv; per-run logs: results/logs/<root>/<run_name>.log
- `--only next` (Batch 18 onwards): the parts of NEXT_PARTS in order, in one process, logged to
  results/logs/queue_next.log. Stop it with results/STOP (the current run finishes first) or by killing it (the
  interrupted run is redone). Running the same command again continues with the first unfinished run.

- `--only plan_paperlike_gleason` (D55) / `--only plan_gleason_baselines` (D56): the same for the parts of PLAN_PAPERLIKE_GLEASON_PARTS / PLAN_GLEASON_BASELINES_PARTS, logged to
  results/logs/queue_plan_paperlike_gleason.log / queue_plan_gleason_baselines.log.
- `--only fixmatch_plus` (D57, additional experiment kept separate from the plan): the parts of FMPLUS_PARTS,
  logged to results/logs/queue_fixmatch_plus.log.
- `--only votematch` (D59, additional experiment kept separate from the plan): the parts of VM_PARTS, logged to
  results/logs/queue_votematch.log.
- `--only votematch_paperlike` (D61, additional experiment kept separate from the plan): the parts of VMRS_PARTS, logged to
  results/logs/queue_votematch_paperlike.log.

Usage: python -I scripts/run_queue.py [--only main|deviations|post|paperproto|plan|sampling|next|plan_paperlike_gleason|plan_gleason_baselines|fixmatch_plus|votematch|votematch_paperlike] [--dry-run]
"""
import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
STOP = ROOT / "results" / "STOP"
STATUS = ROOT / "results" / "queue_status.csv"
LOCK = ROOT / "results" / ".queue.lock"       # one queue at a time: never two GPU workloads in parallel
QMON, QCFG = None, None                       # queue-level thermal monitor and config (hsrl/thermal.py)

MAIN_CFGS = {"supervised": ["method=supervised"], "hsrl": [], "hsrl_no_t2": ["stage1.terms=[1,3]"],
             "hsrl_no_stage1": ["stage1.enabled=false"]}
# DEVIATIONS FROM THE PAPER (fold 0): saved under results/deviations/
DEV_CFGS = {"hsrl_s1e60": ["stage1.epochs=60"], "hsrl_no_t2_s1e60": ["stage1.terms=[1,3]", "stage1.epochs=60"],
            "hsrl_boundary": ["stage1.conf_rule=boundary"]}


def train_job(root, fold, seed, cfg, overrides, config="configs/hsrl_gleason.yaml"):
    name = f"f{fold}s{seed}_{cfg}"
    return {"kind": "train", "root": root, "name": name, "config": config,
            "args": [f"run_name={name}", f"results_root=results/{root}", f"data.fold={fold}", f"seed={seed}", *overrides]}


# Batch 2 (DEVIATIONS): 60-epoch Stage I on all folds and a budget-matched supervised control (60 + 5 epochs)
BATCH2_CFGS = {"hsrl_s1e60": DEV_CFGS["hsrl_s1e60"], "hsrl_no_t2_s1e60": DEV_CFGS["hsrl_no_t2_s1e60"],
               "supervised_e65": ["method=supervised", "supervised.epochs=65"]}


def build_queue():
    q = []
    main = lambda seeds: [train_job("main", f, s, c, o) for s in seeds for f in range(3) for c, o in MAIN_CFGS.items()]
    dev = lambda seeds: [train_job("deviations", 0, s, c, o) for s in seeds for c, o in DEV_CFGS.items()]
    q += main([0]) + dev([0]) + main([1, 2, 3, 4]) + dev([1, 2])
    q += [train_job("deviations", f, s, c, o) for s in range(5) for f in range(3) for c, o in BATCH2_CFGS.items()]
    # Batch 3: soft targets (1-q, q) from labelled-patch votes. HSRL soft runs reuse the Stage I checkpoint of the
    # hard-target run with the same fold, seed and Stage I schedule (Stage I is identical by construction).
    for s in range(5):
        for f in range(3):
            q += [train_job("soft", f, s, "supervised_soft", ["method=supervised", "supervised.targets=soft"]),
                  train_job("soft", f, s, "supervised_soft_e65", ["method=supervised", "supervised.targets=soft",
                                                                  "supervised.epochs=65"]),
                  train_job("soft", f, s, "hsrl_soft", ["stage2.targets=soft", f"stage1.reuse_from=results/main/f{f}s{s}_hsrl"]),
                  train_job("soft", f, s, "hsrl_soft_s1e60", ["stage2.targets=soft", "stage1.epochs=60",
                                                              f"stage1.reuse_from=results/deviations/f{f}s{s}_hsrl_s1e60"])]
    # Batch 4: Map1 excluded (label set labels_benign-drop_excl-r1), hard vs soft. hsrl_soft reuses the Stage I of the
    # hsrl run just before it (same fold, seed, label set).
    ex = "data.exclude_readers=[1]"
    for s in range(5):
        for f in range(3):
            q += [train_job("excl_r1", f, s, "supervised", ["method=supervised", ex]),
                  train_job("excl_r1", f, s, "supervised_soft", ["method=supervised", "supervised.targets=soft", ex]),
                  train_job("excl_r1", f, s, "hsrl", [ex]),
                  train_job("excl_r1", f, s, "hsrl_soft", ["stage2.targets=soft", ex,
                                                          f"stage1.reuse_from=results/excl_r1/f{f}s{s}_hsrl"])]
    # Batch 5a: reader-swap control for §8, Map4 excluded (no grading bias, coverage similar to Map1)
    ex4 = "data.exclude_readers=[4]"
    for s in range(5):
        for f in range(3):
            q += [train_job("excl_r4", f, s, "supervised", ["method=supervised", ex4]),
                  train_job("excl_r4", f, s, "supervised_soft", ["method=supervised", "supervised.targets=soft", ex4]),
                  train_job("excl_r4", f, s, "hsrl", [ex4]),
                  train_job("excl_r4", f, s, "hsrl_soft", ["stage2.targets=soft", ex4,
                                                          f"stage1.reuse_from=results/excl_r4/f{f}s{s}_hsrl"])]
    # Batch 5b: tile-size sensitivity (D9): the 4 main configurations on 1024 px tiles
    for s in range(5):
        for f in range(3):
            q += [train_job("p1024", f, s, c, [*o, "data.tile_size=1024"]) for c, o in MAIN_CFGS.items()]
    # Batch 6: MHIST reproduction of the paper's Table 2 / Table 4 (draw k = labelled draw k, seed k)
    mh = {"supervised": ["method=supervised"], "supervised_full": ["method=supervised", "data.labelled_pct=100"],
          "hsrl": [], "hsrl_no_t2": ["stage1.terms=[1,3]"], "hsrl_no_stage1": ["stage1.enabled=false"],
          "hsrl_triplet": ["stage1.terms=[1]"]}
    for k in range(5):
        q += [train_job("mhist", k, k, c, o, config="configs/mhist.yaml") for c, o in mh.items()]
    # Batch 7: MHIST label curve for supervised training (20% and 50% labelled) and soft targets (1-q, q) from the
    # labelled images' vote counts. hsrl_soft reuses the Stage I of the Batch 6 hsrl run with the same draw.
    for k in range(5):
        q += [train_job("mhist", k, k, "supervised_p20", ["method=supervised", "data.labelled_pct=20"], config="configs/mhist.yaml"),
              train_job("mhist", k, k, "supervised_p50", ["method=supervised", "data.labelled_pct=50"], config="configs/mhist.yaml"),
              train_job("mhist", k, k, "supervised_soft", ["method=supervised", "supervised.targets=soft"], config="configs/mhist.yaml"),
              train_job("mhist", k, k, "hsrl_soft", ["stage2.targets=soft", f"stage1.reuse_from=results/mhist/f{k}s{k}_hsrl"],
                        config="configs/mhist.yaml")]
    # Batch 8 (D41): protocol checks for the 10% gap on MHIST. Diagnostics, not the paper's protocol.
    ep = "eval.per_epoch_test=true"
    for k in range(5):
        mk = lambda c, o: train_job("mhist_protocol", k, k, c, o, config="configs/mhist.yaml")
        q += [mk("supervised_epochlog", ["method=supervised", ep]),
              mk("hsrl_epochlog", [ep, f"stage1.reuse_from=results/mhist/f{k}s{k}_hsrl"]),
              mk("supervised_all10", ["method=supervised", "data.labelled_pct=10all"]),
              mk("hsrl_all10", ["data.labelled_pct=10all"]),
              mk("supervised_r288", ["method=supervised", "augment.resize=288"]),
              mk("hsrl_r288", ["augment.resize=288"])]
    # Batch 9 (D43): random image-level train/test split instead of the official one (label sets labels_p10rs /
    # labels_p100rs, built by the pre job below). Protocol check for the 10% gap, not the paper's protocol.
    rs = {"supervised": ["method=supervised", "data.labelled_pct=10rs"], "hsrl": ["data.labelled_pct=10rs"],
          "hsrl_no_stage1": ["stage1.enabled=false", "data.labelled_pct=10rs"],
          "supervised_full": ["method=supervised", "data.labelled_pct=100rs"]}
    for k in range(5):
        q += [train_job("mhist_randsplit", k, k, c, o, config="configs/mhist.yaml") for c, o in rs.items()]
    # Batch 10 (D45, extension plan step 2): Stage I structural supervision replaced by annotation-aware losses on
    # MHIST (counts only); soft Stage II targets as the matched baseline results/mhist/f{k}s{k}_hsrl_soft.
    for k in range(5):
        q += [train_job("mhist_ext", k, k, c, ["stage2.targets=soft", *o], config="configs/mhist.yaml")
              for c, o in EXT_CFGS.items()]
    # Batch 11 (D45): supported ordering on Gleason with linked, permuted and counts-only votes (information removal,
    # plan §6). Permuted votes are redrawn per seed. Baseline: results/soft/f{f}s{s}_hsrl_soft.
    for s in range(2):
        for f in range(3):
            q += [train_job("gleason_ext", f, s, f"supported_{m}", ["stage2.targets=soft", "stage1.loss=supported",
                                                                     f"data.vote_mode={v}", f"data.vote_seed={s}"])
                  for m, v in (("linked", "linked"), ("permuted", "permuted"), ("counts", "counts_only"))]
    # Batch 12 (D47): the guaranteed gap as the margin of supported ordering. MHIST draws 0-4 first (draws 5-9 follow
    # in Batch 13), then Gleason with linked votes (vs results/gleason_ext/*_supported_linked).
    mg = lambda k: [train_job("mhist_margin", k, k, c, ["stage2.targets=soft", *o], config="configs/mhist.yaml")
                    for c, o in MARGIN_CFGS.items()]
    for k in range(5):
        q += mg(k)
    for s in range(2):
        for f in range(3):
            q += [train_job("gleason_margin", f, s, "supported_gap_linked", ["stage2.targets=soft", "stage1.loss=supported",
                            "stage1.margin=gap", "data.vote_mode=linked", f"data.vote_seed={s}"])]
    # Batch 13 (D46): MHIST draws 5-9 for the Batch 6/7 baselines and the D45 losses, plus the D47 margin runs
    for k in range(5, 10):
        mk = lambda c, o: train_job("mhist_d10", k, k, c, o, config="configs/mhist.yaml")
        q += [mk("hsrl", []), mk("hsrl_soft", ["stage2.targets=soft", f"stage1.reuse_from=results/mhist_d10/f{k}s{k}_hsrl"]),
              mk("supervised", ["method=supervised"]), mk("supervised_soft", ["method=supervised", "supervised.targets=soft"])]
        q += [mk(c, ["stage2.targets=soft", *o]) for c, o in EXT_CFGS.items()] + mg(k)
    # Batch 14 (D46): HSRL rerun control, seed 100 + k on draw k (the later seed= override wins)
    for k in range(10):
        rr = lambda c, o: train_job("mhist_rerun", k, k, c, [*o, f"seed={100 + k}"], config="configs/mhist.yaml")
        q += [rr("hsrl_rerun", []),
              rr("hsrl_soft_rerun", ["stage2.targets=soft", f"stage1.reuse_from=results/mhist_rerun/f{k}s{k}_hsrl_rerun"])]
    q += paperproto_jobs()    # Batch 15 (D48)
    q += plan_jobs()          # Batch 16 (D49)
    q += sampling_jobs()      # Batch 17 (D50)
    return q


EXT_CFGS = {"supported": ["stage1.loss=supported"],
            "supported_random": ["stage1.loss=supported", "stage1.select=random"],
            "supported_conf": ["stage1.loss=supported", "stage1.select=confidence"],
            "interval": ["stage1.loss=interval"],
            "worstcase": ["stage1.loss=interval_worstcase"],
            "joint": ["stage1.loss=joint", "stage1.joint_model=exact"]}
MARGIN_CFGS = {f"supported_{m}": ["stage1.loss=supported", f"stage1.margin={m}"]
               for m in ("gap", "gap_shuffled", "similarity")}


# Batch 15 (D48): can any protocol reproduce the paper's MHIST numbers? Diagnostics, not the paper's protocol.
# A = random split (D43 test sets) + 10% of ALL images labelled; B = A's runs at the best TEST epoch (per-epoch test
# log, read by analysis/epoch_selection.py); C = A + the test images (paths only) in Stage III's unlabelled pool.
# Then C on the official split, with the two ablations it needs as references. Reused references (not rerun):
# results/mhist_randsplit/*_supervised_full, results/mhist/*_supervised_full, results/mhist_protocol/*_all10.
ABL = {"hsrl": [], "no_stage1": ["stage1.enabled=false"], "triplet": ["stage1.terms=[1]"]}


def paperproto_jobs():
    mk = lambda k, c, o: train_job("mhist_paperproto", k, k, c, o, config="configs/mhist.yaml")
    ep = "eval.per_epoch_test=true"
    q = []
    for k in range(5):      # part 1: A (+ B from the per-epoch test log)
        q += [mk(k, "supervised_rs", ["method=supervised", "data.labelled_pct=10allrs"])]
        q += [mk(k, f"{c}_rs", [*o, "data.labelled_pct=10allrs", ep]) for c, o in ABL.items()]
    for k in range(5):      # part 2: C on the random split
        q += [mk(k, f"{c}_rs_tr", [*o, "data.labelled_pct=10allrs_tr"]) for c, o in ABL.items()]
    for k in range(5):      # part 3: official split, 10% of all: missing ablations of A_off, then C_off
        q += [mk(k, f"{c}_all10", [*o, "data.labelled_pct=10all"]) for c, o in ABL.items() if c != "hsrl"]
        q += [mk(k, f"{c}_all10_tr", [*o, "data.labelled_pct=10all_tr"]) for c, o in ABL.items()]
    return q


def paperproto_pre():
    prep = lambda extra, name: {"kind": "pre", "name": f"prepare_mhist_{name}", "done": ROOT /
                                f"data/processed/mhist/labels_p{name}/stats.json",
                                "cmd": [PY, "-I", "data/mhist_prepare.py", "--labelled-of", "all", "--labelled-fracs",
                                        "0.10", *extra]}
    return [prep(["--split", "random"], "10allrs"), prep(["--split", "random", "--transductive"], "10allrs_tr"),
            prep(["--transductive"], "10all_tr")]


def paperproto_post():
    out = "results/mhist_paper_protocol_summary"
    pairs = ["hsrl_rs:supervised_rs", "hsrl_rs:no_stage1_rs", "hsrl_rs:triplet_rs",
             *[f"{c}_rs_tr:{c}_rs" for c in ABL], *[f"{c}_all10_tr:{c}_all10" for c in ABL if c != "hsrl"],
             "hsrl_all10_tr:no_stage1_all10_tr", "hsrl_all10_tr:triplet_all10_tr"]
    return [{"kind": "post", "name": "epoch_selection_paperproto", "cmd": [PY, "-I", "analysis/epoch_selection.py",
             "--root", "results/mhist_paperproto", "--out", out], "done": None},
            {"kind": "post", "name": "aggregate_paperproto", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
             "results/mhist_paperproto", "--out", out, "--pairs", *pairs], "done": None},
            {"kind": "post", "name": "paper_protocol_check", "cmd": [PY, "-I", "analysis/paper_protocol_check.py"], "done": None}]


# Batch 16 (D49): next steps of the extension plan on MHIST. 10 draws (seed = draw), soft Stage II targets, matched
# baseline hsrl_soft (results/mhist, draws 0-4; results/mhist_d10, draws 5-9). Part 1: the plan's §7 baselines
# (agreement weighting; Huai et al. 2018 InML). Part 2: term 2 (plan §5: ablate it, or keep it as a separate
# regulariser). Part 3: remove only the contradicted constraints (plan §6) + a random matched control. Part 4: joint
# loss, exact vs LP relaxation (plan §7, draws 0-4). Part 5: shared pseudo-label threshold study (plan §5); Stage I is
# reused from the tau = 0.85 runs, so only Stages II-III are trained.
SOFT, SUP = "stage2.targets=soft", "stage1.loss=supported"
PLAN_CFGS = {"agree_weighted": ["stage1.loss=agree_weighted"], "inml": ["stage1.loss=inml"]}
TAUS = {"tau70": "0.70", "tau95": "0.95"}


def plan_src(k, cfg):
    """Run whose Stage I checkpoint a Batch 16 job reuses (identical Stage I settings and seed, checked at run time)."""
    root = {"hsrl": ("mhist", "mhist_d10"), "supported": ("mhist_ext", "mhist_d10"),
            "hsrl_no_t2": ("mhist", "mhist_plan")}[cfg][k >= 5]
    return f"results/{root}/f{k}s{k}_{cfg}"


def plan_jobs():
    mk = lambda k, c, o: train_job("mhist_plan", k, k, c, o, config="configs/mhist.yaml")
    q = []
    for k in range(10):      # part 1: published / simple baselines of plan §7
        q += [mk(k, c, [SOFT, *o]) for c, o in PLAN_CFGS.items()]
    for k in range(10):      # part 2: term 2; draws 5-9 first need the hard-target hsrl_no_t2 (Batch 6 has draws 0-4)
        if k >= 5:
            q += [mk(k, "hsrl_no_t2", ["stage1.terms=[1,3]"])]
        q += [mk(k, "hsrl_soft_no_t2", [SOFT, "stage1.terms=[1,3]", f"stage1.reuse_from={plan_src(k, 'hsrl_no_t2')}"]),
              mk(k, "supported_t2reg", [SOFT, SUP, "stage1.free_terms=[2]"])]
    for k in range(10):      # part 3: contradicted constraints
        q += [mk(k, "drop_contradicted", [SOFT, SUP, "stage1.select=not_contradicted"]),
              mk(k, "drop_random", [SOFT, SUP, "stage1.select=random_drop"])]
    for k in range(5):       # part 4: LP relaxation of the joint loss (exact runs: results/mhist_ext/*_joint)
        q += [mk(k, "joint_relax", [SOFT, "stage1.loss=joint", "stage1.joint_model=relax"])]
    for t, v in TAUS.items():   # part 5: pseudo-label threshold, one value at a time
        for k in range(10):
            q += [mk(k, f"hsrl_soft_{t}", [SOFT, f"stage3.tau={v}", f"stage1.reuse_from={plan_src(k, 'hsrl')}"]),
                  mk(k, f"supported_{t}", [SOFT, SUP, f"stage3.tau={v}", f"stage1.reuse_from={plan_src(k, 'supported')}"])]
    return q


def plan_post():
    roots = ["results/mhist", "results/mhist_ext", "results/mhist_d10", "results/mhist_plan"]
    taus = [f"{c}_{t}" for t in TAUS for c in ("hsrl_soft", "supported")]
    new = [*PLAN_CFGS, "hsrl_soft_no_t2", "supported_t2reg", "drop_contradicted", "drop_random", "joint_relax", *taus]
    d45 = ["supported", "interval", "worstcase", "joint"]
    pairs = [*[f"{c}:hsrl_soft" for c in [*PLAN_CFGS, "hsrl_soft_no_t2", "drop_contradicted", "drop_random"]],
             *[f"{c}:{b}" for b in PLAN_CFGS for c in d45], "inml:supervised_soft", "supported:hsrl_soft_no_t2",
             "supported_t2reg:supported", "hsrl_no_t2:hsrl", "drop_contradicted:drop_random", "joint_relax:joint",
             *[f"supported_{t}:hsrl_soft_{t}" for t in TAUS]]
    cov_pairs = ["drop_contradicted:hsrl_soft", "drop_contradicted:drop_random", "agree_weighted:hsrl_soft",
                 "inml:hsrl_soft", "hsrl_soft_no_t2:hsrl_soft", "supported_t2reg:supported", "joint_relax:joint"]
    return [{"kind": "post", "name": "aggregate_mhist_plan", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
             *roots, "--out", "results/mhist_plan_summary", "--cfgs", "hsrl", "hsrl_no_t2", "hsrl_soft",
             "supervised_soft", *d45, *new, "--pairs", *pairs], "done": None},
            {"kind": "post", "name": "pseudo_coverage_mhist_plan", "cmd": [PY, "-I", "analysis/pseudo_coverage.py",
             "--roots", *roots, "--out", "results/mhist_plan_pseudo_coverage", "--pairs", *cov_pairs], "done": None},
            {"kind": "post", "name": "plan_mhist_baselines_check", "cmd": [PY, "-I", "analysis/plan_mhist_baselines_check.py"], "done": None}]


# Batch 17 (D50, amended before running): supported-order tuple sampling (plan §5), MHIST draws 0-9, soft Stage II.
# `sampled` = sampled tuples + HSRL's original loss (all 10 draws first), then `sampled_interval` = the same sampling +
# the plan's interval loss. References: hsrl_soft, supported, interval (results/mhist, mhist_ext, mhist_d10).
def sampling_jobs():
    base = [SOFT, "stage1.loss=supported_sampling", "stage1.log_tuples=false"]
    mk = lambda k, c, o: train_job("mhist_sampling", k, k, c, o, config="configs/mhist.yaml")
    return [mk(k, "sampled", base) for k in range(10)] + \
           [mk(k, "sampled_interval", [*base, "stage1.sampling_base=interval"]) for k in range(10)]


def sampling_post():
    roots = ["results/mhist", "results/mhist_ext", "results/mhist_d10", "results/mhist_sampling"]
    pairs = ["sampled:hsrl_soft", "sampled:supported", "sampled_interval:sampled", "sampled_interval:interval"]
    return [{"kind": "post", "name": "aggregate_mhist_sampling", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
             *roots, "--out", "results/mhist_sampling_summary", "--cfgs", "hsrl_soft", "supported", "interval",
             "sampled", "sampled_interval", "--pairs", *pairs], "done": None},
            {"kind": "post", "name": "pseudo_coverage_mhist_sampling", "cmd": [PY, "-I", "analysis/pseudo_coverage.py",
             "--roots", *roots, "--out", "results/mhist_sampling_pseudo_coverage", "--pairs", *pairs], "done": None},
            {"kind": "post", "name": "plan_mhist_baselines_check", "cmd": [PY, "-I", "analysis/plan_mhist_baselines_check.py"], "done": None}]


# Batch 18 (D51): vote-preserving Stage III ("pseudo-votes") on MHIST, draws 0-9 (seed = draw). Stage I is reused from
# the draw's hsrl / interval run and Stage II has soft targets, so runs differ from hsrl_soft only in Stage III:
# soft targets for the labelled images, the Stage II model's probabilities as soft pseudo-labels, and no threshold
# (tau = 0: whole pool). Controls: no pseudo-labels at all (tau = 1), hard labels on the whole pool, and the same
# Stage III started from the plain soft-label supervised model. One configuration at a time, the main one first.
def votes_jobs():
    mk = lambda k, c, o: train_job("mhist_votes", k, k, c, o, config="configs/mhist.yaml")
    LS, PS, ALL, NONE = "stage3.labelled_targets=soft", "stage3.pseudo_targets=soft", "stage3.tau=0.0", "stage3.tau=1.0"
    hs = lambda k: [SOFT, f"stage1.reuse_from={plan_src(k, 'hsrl')}"]
    iv = lambda k: [SOFT, "stage1.loss=interval",
                    f"stage1.reuse_from=results/{'mhist_ext' if k < 5 else 'mhist_d10'}/f{k}s{k}_interval"]
    sup = ["method=supervised", "supervised.targets=soft", "supervised.then_stage3=true"]
    cfgs = [("pv_all", lambda k: [*hs(k), LS, PS, ALL]),
            ("pv_softlab", lambda k: [*hs(k), LS]),
            ("pv_softpseudo", lambda k: [*hs(k), LS, PS]),
            ("pv_none", lambda k: [*hs(k), LS, NONE]),
            ("supsoft_pv_all", lambda k: [*sup, LS, PS, ALL]),
            ("supsoft_none", lambda k: [*sup, LS, NONE]),
            ("pv_all_sharp", lambda k: [*hs(k), LS, PS, ALL, "stage3.pseudo_temperature=0.5"]),
            ("hard_all", lambda k: [*hs(k), ALL]),
            ("interval_pv_all", lambda k: [*iv(k), LS, PS, ALL])]
    return [mk(k, c, o(k)) for c, o in cfgs for k in range(10)]


def votes_post():
    return [{"kind": "post", "name": "pseudo_votes_check", "cmd": [PY, "-I", "analysis/pseudo_votes_check.py"], "done": None}]


# "Next runs" (2026-11-10): parts in this order, run by `--only next` in one resumable process. A part is
# listed in NEXT_PARTS only once its code is tested and its design is recorded in ASSUMPTIONS.md. The runner re-reads
# this file after each part, so a part added while it is running is picked up without a restart.
# Batch 19 (D52): reader models on Gleason, folds 0-2 x seeds 0-4 (the soft-label supervised runs of Batch 3 are the
# matched baseline: same schedule, labelled set and batch order). Real (linked) vs shuffled (permuted, redrawn per
# seed) reader identities; one head per pathologist, or a shared output with a per-pathologist scale and bias.
READER_CFGS = {f"rh_{m}_{v}": [f"reader_heads.mode={m}", f"data.vote_mode={'linked' if v == 'linked' else 'permuted'}"]
               for m in ("heads", "bias") for v in ("linked", "permuted")}


def readers_jobs():
    return [train_job("gleason_readers", f, s, c, [*o, f"data.vote_seed={s}"], config="configs/readers_gleason.yaml")
            for s in range(5) for f in range(3) for c, o in READER_CFGS.items()]


def readers_post():
    return [{"kind": "post", "name": "per_pathologist_check", "cmd": [PY, "-I", "analysis/per_pathologist_check.py"], "done": None}]


# Batch 20 (D53): FixMatch with our backbone on MHIST draws 0-9 (seed = draw), configs/fixmatch_mhist.yaml.
def fixmatch_jobs():
    return [train_job("mhist_fixmatch", k, k, "fixmatch", [], config="configs/fixmatch_mhist.yaml") for k in range(10)]


def fixmatch_post():
    return [{"kind": "post", "name": "fixmatch_check", "cmd": [PY, "-I", "analysis/fixmatch_check.py"], "done": None}]


# D54: frozen-feature pilot on 100 MHIST draws: Phikon (public pathology foundation model) and, as reference, the
# ImageNet EfficientNet-B2 features of D40. The label set with 100 draws is built by a pre job (draws 0-9 identical
# to data/processed/mhist). The pilots write their own report.md (done marker).
def fm_pre():
    return [{"kind": "pre", "name": "prepare_mhist_d100", "done": ROOT / "data/processed/mhist_d100/labels_p10/stats.json",
             "cmd": [PY, "-I", "data/mhist_prepare.py", "--out", "data/processed/mhist_d100", "--draws", "100",
                     "--labelled-fracs", "0.10"]},
            *[{"kind": "pre", "name": name, "done": ROOT / f"results/{name}/report.md",
               "cmd": [PY, "-I", "hsrl/pilot_frozen.py", "--config", f"configs/{cfg}.yaml"]}
              for name, cfg in (("pilot_fm_mhist", "pilot_fm_mhist"), ("pilot_in_mhist_d100", "pilot_in_mhist_d100"))]]


def fm_post():
    return [{"kind": "post", "name": "foundation_model_pilot_check", "cmd": [PY, "-I", "analysis/foundation_model_pilot_check.py"], "done": None}]


# D55 (2026-11-13), run by `--only plan_paperlike_gleason`; parts in this order.
# Part `paperlike`: the plan's losses and FixMatch on the paper-like MHIST protocol of D48 (random split, 10% of all
# images labelled: labels_p10allrs), draws 0-4 (seed = draw). References already run: results/mhist_paperproto/
# *_hsrl_rs and *_supervised_rs. hsrl_soft_rs reuses the Stage I of hsrl_rs (same draw, seed and Stage I settings).
LP = "data.labelled_pct=10allrs"


def paperlike_jobs():
    mk = lambda k, c, o: train_job("mhist_paperlike", k, k, c, o, config="configs/mhist.yaml")
    q = []
    for k in range(5):
        q += [mk(k, "hsrl_soft_rs", [SOFT, LP, f"stage1.reuse_from=results/mhist_paperproto/f{k}s{k}_hsrl_rs"]),
              mk(k, "supported_rs", [SOFT, SUP, LP]),
              mk(k, "interval_rs", [SOFT, "stage1.loss=interval", LP]),
              mk(k, "supervised_soft_rs", ["method=supervised", "supervised.targets=soft", LP])]
    q += [train_job("mhist_paperlike", k, k, "fixmatch_rs", [LP], config="configs/fixmatch_mhist.yaml") for k in range(5)]
    return q


# Part `linkage5`: Batch 11's supported ordering on Gleason with linked / permuted / counts-only votes, seeds 2-4, so the
# linkage test has the 5 seeds the plan asks for (seeds 0-1: results/gleason_ext, identical settings).
def linkage5_jobs():
    return [train_job("gleason_ext", f, s, f"supported_{m}", [SOFT, SUP, f"data.vote_mode={v}", f"data.vote_seed={s}"])
            for s in range(2, 5) for f in range(3)
            for m, v in (("linked", "linked"), ("permuted", "permuted"), ("counts", "counts_only"))]


# Part `gleason_drop`: plan §6 on the dataset with real reader links: drop only the hinges the linked votes prove false,
# and the matched random control (D49's MHIST design), folds 0-2 x seeds 0-4. Baselines: results/soft/*_hsrl_soft,
# results/gleason_ext/*_supported_linked.
def gleason_drop_jobs():
    lk = lambda s: [SOFT, SUP, "data.vote_mode=linked", f"data.vote_seed={s}"]
    return [train_job("gleason_drop", f, s, c, [*lk(s), f"stage1.select={sel}"])
            for s in range(5) for f in range(3)
            for c, sel in (("drop_contradicted_linked", "not_contradicted"), ("drop_random_linked", "random_drop"))]


def plan_paperlike_gleason_post():
    return [{"kind": "post", "name": "plan_paperlike_gleason_check", "cmd": [PY, "-I", "analysis/plan_paperlike_gleason_check.py"], "done": None}]


# D56 (2026-11-18): the plan's §4 and §7
# items still open on Gleason, folds 0-2 x seeds 0-4, soft Stage II, `results/gleason_plan/`. Parts in priority order:
# matched controls of supported ordering (is the gain the certificate, or just fewer hinges?), the §7 baselines
# (agreement weighting, InML), the interval loss, then joint vs independent worst case (counts only: the joint loss
# uses vote counts by construction, so its worst-case comparator does too). References: results/soft/*_hsrl_soft,
# results/gleason_ext/*_supported_{linked,counts} (5 seeds since D55).
N2_CFGS = {"gleason_controls": {"supported_random_linked": (["stage1.loss=supported", "stage1.select=random"], "linked"),
                                "supported_conf_linked": (["stage1.loss=supported", "stage1.select=confidence"], "linked")},
           "gleason_baselines": {"agree_weighted": (["stage1.loss=agree_weighted"], "linked"),
                                 "inml": (["stage1.loss=inml"], "linked")},
           "gleason_interval": {"interval_linked": (["stage1.loss=interval"], "linked")},
           "gleason_joint": {"worstcase_counts": (["stage1.loss=interval_worstcase"], "counts_only"),
                             "joint_relax_counts": (["stage1.loss=joint", "stage1.joint_model=relax"], "counts_only")}}


def plan_gleason_baselines_jobs(part):
    return [train_job("gleason_plan", f, s, c, [SOFT, *o, f"data.vote_mode={m}", f"data.vote_seed={s}"])
            for s in range(5) for f in range(3) for c, (o, m) in N2_CFGS[part].items()]


def plan_gleason_baselines_post():
    return [{"kind": "post", "name": "plan_gleason_baselines_check", "cmd": [PY, "-I", "analysis/plan_gleason_baselines_check.py"], "done": None}]


# D57, ADDITIONAL EXPERIMENT kept separate from the extension plan (2026-11-27): FixMatch+, `results/fixmatch_plus/`, run by `--only fixmatch_plus`.
# Part `fmplus_select`: four candidates on the official MHIST split, draws 0-4; the config is chosen on VALIDATION
# balanced accuracy only (analysis/fixmatch_plus_check.py --select; D53's own runs are the `fm_default` candidate).
# Part `fmplus_confirm`: the chosen config on the held-out draws 5-9 (official split) and on the paper-like protocol,
# draws 0-4. Nothing is run if `fm_default` is chosen (D53 and D55 already cover it).
FMP_CONFIG = "configs/fixmatch_plus_mhist.yaml"
FMP_SELECTED = ROOT / "results" / "fixmatch_plus_summary" / "selected.json"
_EMA, _COS, _DA = "fixmatch.ema_decay=0.999", "fixmatch.schedule=cosine", "fixmatch.dist_align=true"
FMPLUS_CFGS = {"fm_ema": [_EMA], "fm_ema_cos": [_EMA, _COS], "fm_ema_cos_da": [_EMA, _COS, _DA],
               "fm_ema_cos_da_long": [_EMA, _COS, _DA, "fixmatch.steps=3600"]}


def fmplus_select_jobs():
    return [train_job("fixmatch_plus", k, k, c, o, config=FMP_CONFIG) for k in range(5) for c, o in FMPLUS_CFGS.items()]


def fmplus_selected():
    import json
    return json.load(open(FMP_SELECTED))["cfg"] if FMP_SELECTED.exists() else None


def fmplus_confirm_jobs():
    c = fmplus_selected()
    if c not in FMPLUS_CFGS:        # not chosen yet (a selection run is missing), or fm_default: nothing new to run
        return []
    o = FMPLUS_CFGS[c]
    return ([train_job("fixmatch_plus", k, k, c, o, config=FMP_CONFIG) for k in range(5, 10)] +
            [train_job("fixmatch_plus", k, k, f"{c}_rs", [*o, LP], config=FMP_CONFIG) for k in range(5)])


def fmplus_select_post():
    return [{"kind": "post", "name": "fixmatch_plus_select", "cmd": [PY, "-I", "analysis/fixmatch_plus_check.py", "--select"],
             "done": None}]


def fmplus_post():
    return [{"kind": "post", "name": "fixmatch_plus_check", "cmd": [PY, "-I", "analysis/fixmatch_plus_check.py"], "done": None}]


# D59 ADDITIONAL EXPERIMENT, kept separate from the extension plan (2026-12-07): VoteMatch on
# MHIST, `results/votematch/`, run by `--only votematch`. Two versions on FixMatch+ (D57's chosen config, which is
# configs/votematch_mhist.yaml as it stands), official split, draws 0-9. The baseline is D57's own FixMatch+ runs
# (results/fixmatch_plus/f{k}s{k}_fm_ema_cos_da_long), same draws and seeds. Readings: analysis/votematch_check.py.
VM_CONFIG = "configs/votematch_mhist.yaml"
VM_CFGS = {"vm_soft": ["fixmatch.targets=soft"],
           "vm_full": ["fixmatch.targets=soft", "fixmatch.uncertain_weight=1.0"]}


def votematch_jobs():
    return [train_job("votematch", k, k, c, o, config=VM_CONFIG) for k in range(10) for c, o in VM_CFGS.items()]


def votematch_post():
    return [{"kind": "post", "name": "votematch_check", "cmd": [PY, "-I", "analysis/votematch_check.py"], "done": None}]


PARTS = {"votes": (votes_jobs, list, votes_post), "readers": (readers_jobs, list, readers_post),
         "fixmatch": (fixmatch_jobs, list, fixmatch_post), "fm_pilot": (list, fm_pre, fm_post),
         "paperlike": (paperlike_jobs, list, plan_paperlike_gleason_post), "linkage5": (linkage5_jobs, list, plan_paperlike_gleason_post),
         "gleason_drop": (gleason_drop_jobs, list, plan_paperlike_gleason_post)}
PARTS["votes_retry"] = PARTS["votes"]       # second pass: reruns any run that failed (e.g. f0s0_pv_all, 2026-11-11)
PARTS["retry_all"] = (lambda: votes_jobs() + readers_jobs() + fixmatch_jobs(), list,
                      lambda: votes_post() + readers_post() + fixmatch_post())
NEXT_PARTS = ["votes", "votes_retry", "readers", "fm_pilot", "fixmatch", "retry_all"]
PARTS["plan_paperlike_gleason_retry"] = (lambda: paperlike_jobs() + linkage5_jobs() + gleason_drop_jobs(), list, plan_paperlike_gleason_post)
PLAN_PAPERLIKE_GLEASON_PARTS = ["paperlike", "linkage5", "gleason_drop", "plan_paperlike_gleason_retry"]
PARTS.update({k: ((lambda k=k: plan_gleason_baselines_jobs(k)), list, plan_gleason_baselines_post) for k in N2_CFGS})
PARTS["plan_gleason_baselines_retry"] = (lambda: [j for k in N2_CFGS for j in plan_gleason_baselines_jobs(k)], list, plan_gleason_baselines_post)
PLAN_GLEASON_BASELINES_PARTS = [*N2_CFGS, "plan_gleason_baselines_retry"]
PARTS.update({"fmplus_select": (fmplus_select_jobs, list, fmplus_select_post),
              "fmplus_confirm": (fmplus_confirm_jobs, list, fmplus_post),
              "fmplus_select_retry": (fmplus_select_jobs, list, fmplus_select_post),   # reruns failed runs, reselects
              "fmplus_confirm_retry": (fmplus_confirm_jobs, list, fmplus_post)})
FMPLUS_PARTS = ["fmplus_select", "fmplus_confirm", "fmplus_select_retry", "fmplus_confirm_retry"]
PARTS.update({"votematch": (votematch_jobs, list, votematch_post),
              "votematch_retry": (votematch_jobs, list, votematch_post)})     # second pass reruns any failed run
VM_PARTS = ["votematch", "votematch_retry"]

# D61 ADDITIONAL EXPERIMENT, kept separate from the extension plan (2026-12-11): VoteMatch with soft votes (D59's vm_soft) on the paper-like protocol (random split, 10% of
# all images labelled), draws 0-4, seed = draw, `results/votematch/`, run by `--only votematch_paperlike`. The baseline is D57's
# own paper-like FixMatch+ runs (results/fixmatch_plus/f{k}s{k}_fm_ema_cos_da_long_rs): same config, draws and seeds;
# only fixmatch.targets differs. Readings: analysis/votematch_paperlike_check.py.
VMRS_CFGS = {"vm_soft_rs": [*VM_CFGS["vm_soft"], LP]}


def votematch_paperlike_jobs():
    return [train_job("votematch", k, k, c, o, config=VM_CONFIG) for k in range(5) for c, o in VMRS_CFGS.items()]


def votematch_paperlike_post():
    return [{"kind": "post", "name": "votematch_paperlike_check", "cmd": [PY, "-I", "analysis/votematch_paperlike_check.py"],
             "done": None}]


PARTS.update({"votematch_paperlike": (votematch_paperlike_jobs, list, votematch_paperlike_post),
              "votematch_paperlike_retry": (votematch_paperlike_jobs, list, votematch_paperlike_post)})   # second pass reruns any failed run
VMRS_PARTS = ["votematch_paperlike", "votematch_paperlike_retry"]
PART_LISTS = {"next": "NEXT_PARTS", "plan_paperlike_gleason": "PLAN_PAPERLIKE_GLEASON_PARTS", "plan_gleason_baselines": "PLAN_GLEASON_BASELINES_PARTS",
              "fixmatch_plus": "FMPLUS_PARTS", "votematch": "VM_PARTS",
              "votematch_paperlike": "VMRS_PARTS"}     # --only <key>: the parts of that list


def pre_jobs():
    """Run before the training queue (batch 9): the fine-tuned-feature pilot (D42; needs only the finished Batch 6
    supervised checkpoints) and the random-split MHIST label sets that the Batch 9 training jobs read (D43)."""
    return [{"kind": "pre", "name": "pilot_ft_mhist", "cmd": [PY, "-I", "hsrl/pilot_frozen.py", "--config",
             "configs/pilot_ft_mhist.yaml"], "done": ROOT / "results/pilot_ft_mhist/report.md"},
            {"kind": "pre", "name": "prepare_mhist_randsplit", "cmd": [PY, "-I", "data/mhist_prepare.py", "--split", "random",
             "--labelled-fracs", "0.10", "1.0"], "done": ROOT / "data/processed/mhist/labels_p100rs/stats.json"},
            *paperproto_pre()]


def post_jobs():
    jobs = [{"kind": "post", "name": f"census_f{f}s{s}_hsrl",
             "cmd": [PY, "-I", "analysis/tuple_census.py", "--run", f"results/main/f{f}s{s}_hsrl", "--epochs", "0,29"],
             "done": ROOT / f"results/main/f{f}s{s}_hsrl/census/census_v2.done"} for f in range(3) for s in range(5)]
    jobs += [{"kind": "post", "name": "census_aggregate", "cmd": [PY, "-I", "analysis/census_aggregate.py"], "done": None},
             {"kind": "post", "name": "aggregate_main", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots", "results/main",
              "--out", "results/main_summary", "--pairs", "hsrl:supervised", "hsrl:hsrl_no_t2", "hsrl:hsrl_no_stage1",
              "hsrl_no_t2:supervised", "hsrl_no_stage1:supervised"], "done": None},
             {"kind": "post", "name": "aggregate_deviations", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/main", "results/deviations", "--folds", "0", "--seeds", "0", "1", "2", "--out", "results/deviations_summary",
              "--pairs", "hsrl_s1e60:hsrl", "hsrl_no_t2_s1e60:hsrl_no_t2", "hsrl_s1e60:hsrl_no_t2_s1e60", "hsrl_boundary:hsrl"],
              "done": None},
             {"kind": "post", "name": "tsne_f0s0", "cmd": [PY, "-I", "analysis/tsne.py", "--root", "results/main", "--fold", "0",
              "--seed", "0", "--out", "results/main_summary"], "done": ROOT / "results/main_summary/tsne_f0s0_label.png"}]
    # batch 2: census on the 60-epoch HSRL runs, then the 30- vs 60-epoch / matched-budget comparison
    jobs += [{"kind": "post", "name": f"census_f{f}s{s}_hsrl_s1e60",
              "cmd": [PY, "-I", "analysis/tuple_census.py", "--run", f"results/deviations/f{f}s{s}_hsrl_s1e60", "--epochs", "0,29,59"],
              "done": ROOT / f"results/deviations/f{f}s{s}_hsrl_s1e60/census/census_v2.done"} for f in range(3) for s in range(5)]
    jobs += [{"kind": "post", "name": "census_aggregate_s1e60", "cmd": [PY, "-I", "analysis/census_aggregate.py", "--root",
              "results/deviations", "--cfg", "hsrl_s1e60", "--out", "results/census_summary_s1e60"], "done": None},
             {"kind": "post", "name": "aggregate_budget", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots", "results/main",
              "results/deviations", "--out", "results/budget_summary", "--cfgs", "supervised", "hsrl", "hsrl_no_t2",
              "supervised_e65", "hsrl_s1e60", "hsrl_no_t2_s1e60", "--pairs", "hsrl_s1e60:hsrl", "hsrl_no_t2_s1e60:hsrl_no_t2",
              "supervised_e65:supervised", "hsrl_s1e60:supervised_e65", "hsrl_no_t2_s1e60:supervised_e65",
              "hsrl_s1e60:hsrl_no_t2_s1e60"], "done": None}]
    # batch 3: soft-target comparison and pseudo-label precision/coverage over all runs
    jobs += [{"kind": "post", "name": "aggregate_soft", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots", "results/main",
              "results/deviations", "results/soft", "--out", "results/soft_summary", "--cfgs", "supervised", "supervised_e65",
              "supervised_soft", "supervised_soft_e65", "hsrl", "hsrl_s1e60", "hsrl_soft", "hsrl_soft_s1e60", "--pairs",
              "supervised_soft:supervised", "supervised_soft_e65:supervised_e65", "hsrl_soft:hsrl", "hsrl_soft_s1e60:hsrl_s1e60",
              "hsrl_soft:supervised_soft", "hsrl_soft_s1e60:supervised_soft_e65"], "done": None},
             {"kind": "post", "name": "pseudo_coverage", "cmd": [PY, "-I", "analysis/pseudo_coverage.py", "--roots", "results/main",
              "results/deviations", "results/soft", "--out", "results/pseudo_coverage"], "done": None}]
    # batch 4: Map1 excluded, soft vs hard within the setting, with the with-Map1 shift alongside for reference
    jobs += [{"kind": "post", "name": "aggregate_excl_r1", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/excl_r1", "--out", "results/excl_r1_summary", "--pairs", "supervised_soft:supervised", "hsrl_soft:hsrl",
              "hsrl:supervised", "hsrl_soft:supervised_soft"], "done": None},
             {"kind": "post", "name": "class_shift", "cmd": [PY, "-I", "analysis/class_shift.py", "--setting", "with Map1",
              "results/main", "results/soft", "--setting", "Map1 excluded", "results/excl_r1", "results/excl_r1",
              "--out", "results/excl_r1_summary"], "done": None}]
    # batch 5: reader swap (three settings side by side) and the 1024 px sensitivity check
    jobs += [{"kind": "post", "name": "aggregate_excl_r4", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/excl_r4", "--out", "results/excl_r4_summary", "--pairs", "supervised_soft:supervised", "hsrl_soft:hsrl"],
              "done": None},
             {"kind": "post", "name": "class_shift_reader_swap", "cmd": [PY, "-I", "analysis/class_shift.py",
              "--setting", "with Map1", "results/main", "results/soft", "--setting", "Map1 excluded", "results/excl_r1",
              "results/excl_r1", "--setting", "Map4 excluded", "results/excl_r4", "results/excl_r4",
              "--out", "results/reader_swap_summary"], "done": None},
             {"kind": "post", "name": "aggregate_p1024", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots", "results/p1024",
              "--out", "results/p1024_summary", "--pairs", "hsrl:supervised", "hsrl:hsrl_no_t2", "hsrl:hsrl_no_stage1",
              "hsrl_no_t2:supervised"], "done": None}]
    jobs += [{"kind": "post", "name": "aggregate_mhist", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots", "results/mhist",
              "--out", "results/mhist_summary", "--pairs", "hsrl:supervised", "hsrl:hsrl_no_stage1", "hsrl:hsrl_triplet",
              "hsrl:hsrl_no_t2", "supervised_full:supervised", "supervised_full:hsrl", "supervised_p20:supervised",
              "supervised_p50:supervised", "supervised_soft:supervised", "hsrl_soft:hsrl", "hsrl_soft:supervised_soft"],
              "done": None}]
    # batch 7: MHIST counts-only census (linked verdicts all skipped: no reader identities) and equal-coverage precision
    jobs += [{"kind": "post", "name": f"census_mhist_f{k}s{k}_hsrl",
              "cmd": [PY, "-I", "analysis/tuple_census.py", "--run", f"results/mhist/f{k}s{k}_hsrl", "--epochs", "0,29"],
              "done": ROOT / f"results/mhist/f{k}s{k}_hsrl/census/census_v2.done"} for k in range(5)]
    jobs += [{"kind": "post", "name": "census_aggregate_mhist", "cmd": [PY, "-I", "analysis/census_aggregate.py", "--root",
              "results/mhist", "--cfg", "hsrl", "--out", "results/mhist_census_summary"], "done": None},
             {"kind": "post", "name": "pseudo_coverage_mhist", "cmd": [PY, "-I", "analysis/pseudo_coverage.py", "--roots",
              "results/mhist", "--out", "results/mhist_pseudo_coverage", "--pairs", "hsrl_no_t2:hsrl", "hsrl_no_stage1:hsrl",
              "hsrl_triplet:hsrl", "hsrl_soft:hsrl"], "done": None}]
    # batch 8: protocol checks (D41) and the counts-only frozen-feature pilot on MHIST (D40, exploratory)
    jobs += [{"kind": "post", "name": "epoch_selection_mhist", "cmd": [PY, "-I", "analysis/epoch_selection.py", "--root",
              "results/mhist_protocol", "--out", "results/mhist_protocol_summary"], "done": None},
             {"kind": "post", "name": "aggregate_mhist_protocol", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/mhist", "results/mhist_protocol", "--out", "results/mhist_protocol_summary", "--cfgs", "supervised",
              "hsrl", "supervised_epochlog", "hsrl_epochlog", "supervised_all10", "hsrl_all10", "supervised_r288", "hsrl_r288",
              "--pairs", "supervised_all10:supervised", "hsrl_all10:hsrl", "supervised_r288:supervised", "hsrl_r288:hsrl",
              "hsrl_all10:supervised_all10", "hsrl_r288:supervised_r288"], "done": None},
             {"kind": "post", "name": "pilot_frozen_mhist", "cmd": [PY, "-I", "hsrl/pilot_frozen.py", "--config",
              "configs/pilot_frozen_mhist.yaml"], "done": ROOT / "results/pilot_frozen_mhist/report.md"}]
    # batch 9: random-split runs (D43). Their test sets differ from the official one, so they are summarised on their
    # own; comparisons with results/mhist are of means, not paired.
    jobs += [{"kind": "post", "name": "aggregate_mhist_randsplit", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/mhist_randsplit", "--out", "results/mhist_randsplit_summary", "--pairs", "hsrl:supervised",
              "hsrl:hsrl_no_stage1", "hsrl_no_stage1:supervised", "supervised_full:supervised", "supervised_full:hsrl"],
              "done": None}]
    # batches 10-11 (D45): annotation-aware Stage I losses vs HSRL's (same draws / folds and seeds, soft Stage II)
    ext = list(EXT_CFGS)
    jobs += [{"kind": "post", "name": "aggregate_mhist_ext", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/mhist", "results/mhist_ext", "--out", "results/mhist_ext_summary", "--cfgs", "supervised_soft",
              "hsrl_soft", *ext, "--pairs", *[f"{c}:hsrl_soft" for c in ext], "supported:supported_random",
              "supported:supported_conf", "joint:worstcase", "joint:interval", *[f"{c}:supervised_soft" for c in ext]],
              "done": None},
             {"kind": "post", "name": "pseudo_coverage_mhist_ext", "cmd": [PY, "-I", "analysis/pseudo_coverage.py", "--roots",
              "results/mhist", "results/mhist_ext", "--out", "results/mhist_ext_pseudo_coverage", "--pairs",
              *[f"{c}:hsrl_soft" for c in ext], "supported:supported_random", "supported:supported_conf",
              "joint:worstcase"], "done": None}]
    gl = ["supported_linked", "supported_permuted", "supported_counts"]
    jobs += [{"kind": "post", "name": "aggregate_gleason_ext", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/soft", "results/gleason_ext", "--seeds", "0", "1", "--out", "results/gleason_ext_summary", "--cfgs",
              "supervised_soft", "hsrl_soft", *gl, "--pairs", "supported_linked:supported_permuted",
              "supported_linked:supported_counts", "supported_permuted:supported_counts", *[f"{c}:hsrl_soft" for c in gl]],
              "done": None},
             {"kind": "post", "name": "pseudo_coverage_gleason_ext", "cmd": [PY, "-I", "analysis/pseudo_coverage.py",
              "--roots", "results/soft", "results/gleason_ext", "--out", "results/gleason_ext_pseudo_coverage", "--pairs",
              *[f"{c}:hsrl_soft" for c in gl], "supported_linked:supported_permuted"], "done": None}]
    # batches 12-14 (D46, D47): pre-registered readings, plus the full 10-draw MHIST and Gleason margin summaries
    mr = ["results/mhist", "results/mhist_ext", "results/mhist_d10", "results/mhist_margin", "results/mhist_rerun"]
    jobs += [{"kind": "post", "name": "followup_check", "cmd": [PY, "-I", "analysis/followup_check.py"], "done": None},
             {"kind": "post", "name": "aggregate_mhist_d10", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots", *mr,
              "--out", "results/mhist_d10_summary", "--cfgs", "hsrl", "hsrl_soft", "supervised", "supervised_soft",
              "hsrl_soft_rerun", *ext, *MARGIN_CFGS, "--pairs", *[f"{c}:hsrl_soft" for c in [*ext, *MARGIN_CFGS]],
              "supported_gap:supported", "supported_gap:supported_gap_shuffled", "hsrl:supervised",
              "hsrl_soft:supervised_soft", "hsrl_soft_rerun:hsrl_soft"], "done": None},
             {"kind": "post", "name": "pseudo_coverage_mhist_d10", "cmd": [PY, "-I", "analysis/pseudo_coverage.py", "--roots",
              *mr, "--out", "results/mhist_d10_pseudo_coverage", "--pairs", *[f"{c}:hsrl_soft" for c in [*ext, *MARGIN_CFGS]],
              "supported_gap:supported"], "done": None},
             {"kind": "post", "name": "aggregate_gleason_margin", "cmd": [PY, "-I", "analysis/aggregate_runs.py", "--roots",
              "results/soft", "results/gleason_ext", "results/gleason_margin", "--seeds", "0", "1", "--out",
              "results/gleason_margin_summary", "--cfgs", "hsrl_soft", "supported_linked", "supported_gap_linked",
              "--pairs", "supported_gap_linked:supported_linked", "supported_gap_linked:hsrl_soft"], "done": None}]
    jobs += paperproto_post()    # Batch 15 (D48)
    jobs += plan_post()          # Batch 16 (D49)
    jobs += sampling_post()      # Batch 17 (D50)
    return jobs


def run_side_jobs(jobs, kind):
    """Pre/post jobs: skipped when their done marker exists; a failure is logged and the queue goes on."""
    for j in jobs:
        check_stop()
        if j["done"] is not None and Path(j["done"]).exists():
            continue
        gate()
        t0 = time.time()
        print(f"[{kind}] {j['name']}  ({time.strftime('%H:%M:%S')})", flush=True)
        rc = run(j["cmd"], ROOT / "results" / "logs" / kind / f"{j['name']}.log")
        log_status({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "job": f"{kind}/{j['name']}",
                    "status": "ok" if rc == 0 else f"FAILED rc={rc}", "sec": round(time.time() - t0)})
        if rc != 0:
            print(f"  FAILED (rc={rc}); see results/logs/{kind}/{j['name']}.log", flush=True)


def log_status(row):
    new = not STATUS.exists()
    with open(STATUS, "a", newline="") as f:
        w = csv.DictWriter(f, ["time", "job", "status", "sec"])
        if new:
            w.writeheader()
        w.writerow(row)


def check_stop():
    if STOP.exists():
        STOP.unlink()
        print(f"STOP file found: exiting cleanly. Rerun the same command to resume where it stopped.", flush=True)
        sys.exit(0)


def run(cmd, log_path):
    """Run one job (same command, working directory and output as before). With thermal monitoring on, a backstop
    suspends the job's process tree if a device stays at or above its hard threshold for backstop.sustain_s, and
    resumes it at the resume threshold. Suspending only pauses the job; it cannot change its results."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w") as lf:
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT)
        if QMON is None or not QCFG["backstop"]["enabled"]:
            return p.wait()
        return _watch(p)


def _tree(pid):
    try:
        import psutil
        proc = psutil.Process(pid)
        return [proc, *proc.children(recursive=True)]
    except Exception:
        return []


def _watch(p):
    hot_since, suspended = None, []
    while True:
        try:
            p.wait(timeout=1.0)
            break
        except subprocess.TimeoutExpired:
            pass
        g, c = QMON.temps()
        over = (g is not None and g >= QCFG["gpu"]["hard_c"]) or (c is not None and c >= QCFG["cpu"]["hard_c"])
        safe = (g is None or g <= QCFG["gpu"]["resume_c"]) and (c is None or c <= QCFG["cpu"]["resume_c"])
        if not suspended:
            hot_since = (hot_since or time.time()) if over else None
            if hot_since and time.time() - hot_since >= QCFG["backstop"]["sustain_s"]:
                suspended = _tree(p.pid)
                for q in suspended:
                    try:
                        q.suspend()
                    except Exception:
                        pass
                print(f"[thermal] backstop: job suspended (GPU {g} C, CPU {c} C)", flush=True)
                QMON.write_log("backstop: job suspended")
        elif safe:
            for q in reversed(suspended):
                try:
                    q.resume()
                except Exception:
                    pass
            print(f"[thermal] backstop: job resumed (GPU {g} C, CPU {c} C)", flush=True)
            QMON.write_log("backstop: job resumed")
            suspended, hot_since = [], None
    for q in reversed(suspended):
        try:
            q.resume()
        except Exception:
            pass
    return p.returncode


def gate():
    """Before each job: wait until GPU and CPU are at or below the start-gate temperatures (configs/thermal.yaml)."""
    if QMON is not None:
        from hsrl.thermal import wait_until_cool
        waited = wait_until_cool(QCFG, QMON, log=lambda m: print(m, flush=True))
        if waited >= 5:
            print(f"[thermal] start gate passed after {waited:.0f} s", flush=True)


def start_thermal():
    """Queue-level monitoring (log results/logs/thermal_queue.csv), the single-queue lock and the start gate."""
    global QMON, QCFG
    import atexit
    import os
    try:
        import psutil
        if LOCK.exists():
            pid = int(LOCK.read_text().split()[0])
            cmd = " ".join(psutil.Process(pid).cmdline()) if psutil.pid_exists(pid) else ""
            if "run_queue" in cmd:
                sys.exit(f"another queue is already running (pid {pid}). Stop it first (results/STOP), or delete "
                         f"{LOCK} if that process is not a queue.")
            if "posthoc_check" in cmd or "robustness_check" in cmd:     # D58 / D62 GPU inference (2026-12-11)
                sys.exit(f"a GPU analysis is running (pid {pid}: {cmd}). Wait for it to finish; never two GPU jobs.")
    except (ImportError, ValueError, IndexError, OSError):
        pass
    except Exception as e:
        if type(e).__name__ not in ("NoSuchProcess", "AccessDenied", "ZombieProcess"):
            raise
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    LOCK.write_text(f"{os.getpid()} {time.strftime('%Y-%m-%d %H:%M:%S')}" + chr(10))

    def release():
        try:
            if LOCK.exists() and LOCK.read_text().split()[0] == str(os.getpid()):
                LOCK.unlink()
        except Exception:
            pass
    atexit.register(release)
    sys.path.insert(0, str(ROOT))
    try:
        from hsrl.thermal import ThermalMonitor, load_thermal_config
        QCFG = load_thermal_config()
        if QCFG.get("enabled", True):
            QMON = ThermalMonitor({**QCFG, "log_interval_s": 5.0}, log_path=ROOT / "results" / "logs" / "thermal_queue.csv")
            print(f"[thermal] queue monitoring on: GPU {QMON.gpu.kind or 'unavailable'}, CPU "
                  f"{QMON.cpu.kind or 'unavailable'}; log results/logs/thermal_queue.csv", flush=True)
    except Exception as e:
        QMON = None
        print(f"[thermal] queue monitoring off ({type(e).__name__}: {e})", flush=True)


class Tee:
    """Console output that is also appended to a log file (used by `--only next`, so a resumed queue keeps one log)."""

    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.f, self.out = open(path, "a", encoding="utf-8"), sys.stdout

    def write(self, s):
        self._console("write", s)
        self.f.write(s)

    def flush(self):
        self._console("flush")
        self.f.flush()

    def _console(self, op, *a):
        """Engineering fix (2026-12-07, D59): when the window or shell that started the queue goes away, its console
        handle becomes invalid (OSError 22) and used to kill the queue between runs. Now the console is dropped and the
        log file keeps everything. No effect on any run."""
        if self.out is None:
            return
        try:
            getattr(self.out, op)(*a)
        except (OSError, ValueError):
            self.out = None


def load_defs():
    """A fresh copy of this file's job definitions (parts registered since this process started)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_queue_defs", Path(__file__).resolve())
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_next(args):
    """`--only next` / `--only plan_paperlike_gleason`: the parts of NEXT_PARTS / PLAN_PAPERLIKE_GLEASON_PARTS (PART_LISTS) in order. Stop with
    results/STOP (the current run finishes first) or by killing the process (the interrupted run is redone); rerun the
    same command to continue. Finished runs are skipped."""
    lst = PART_LISTS[args.only]
    if not args.dry_run:
        sys.stdout = Tee(ROOT / "results" / "logs" / f"queue_{args.only}.log")
        print(f"=== {args.only} runs: started {time.strftime('%Y-%m-%d %H:%M:%S')} ===", flush=True)
        if STOP.exists():
            STOP.unlink()
            print("removed a leftover results/STOP file", flush=True)
    seen = []
    while True:
        try:
            defs = load_defs()
        except Exception as e:      # e.g. the file is being edited: stop cleanly, finished runs are kept
            print(f"could not re-read the job definitions ({type(e).__name__}: {e}); rerun the same command", flush=True)
            sys.exit(1)
        parts = [p for p in getattr(defs, lst) if p not in seen]
        if not parts:
            break
        jobs, pre, post = (f() for f in defs.PARTS[parts[0]])
        print(f"--- part '{parts[0]}' ({len(seen) + 1} of {len(getattr(defs, lst))} registered) ---", flush=True)
        execute(jobs, pre, post, args)
        seen.append(parts[0])
    if not args.dry_run:
        print("queue finished", flush=True)


def execute(queue, pre, post, args):
    todo = [j for j in queue if not (ROOT / "results" / j["root"] / j["name"] / "metrics.json").exists()]
    pre = [j for j in pre if not Path(j["done"]).exists()]
    print(f"{len(pre)} pre jobs to run; {len(queue)} training jobs, {len(queue) - len(todo)} done, {len(todo)} to run",
          flush=True)
    if args.dry_run:
        for j in pre:
            print("pre", j["name"], " ".join(j["cmd"][2:]))
        for j in todo:
            print(j["root"], j["name"], " ".join(j["args"]))
        return
    run_side_jobs(pre, "pre")
    for i, j in enumerate(todo):
        check_stop()
        if args.stop_after and time.strftime("%H:%M") >= args.stop_after:
            print(f"--stop-after {args.stop_after} reached: {len(todo) - i} training jobs not started", flush=True)
            break
        gate()
        run_dir = ROOT / "results" / j["root"] / j["name"]
        args_ = list(j["args"]) + (["overwrite=true"] if run_dir.exists() else [])
        t0 = time.time()
        print(f"[{i + 1}/{len(todo)}] {j['root']}/{j['name']}  ({time.strftime('%H:%M:%S')})", flush=True)
        rc = run([PY, "-I", "hsrl/train.py", "--config", j.get("config", "configs/hsrl_gleason.yaml"), *args_],
                 ROOT / "results" / "logs" / j["root"] / f"{j['name']}.log")
        log_status({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "job": f"{j['root']}/{j['name']}",
                    "status": "ok" if rc == 0 else f"FAILED rc={rc}", "sec": round(time.time() - t0)})
        if rc != 0:
            print(f"  FAILED (rc={rc}); see results/logs/{j['root']}/{j['name']}.log. Continuing with the next job.", flush=True)
    run_side_jobs(post, "post")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["main", "deviations", "post", "paperproto", "plan", "sampling", "next", "plan_paperlike_gleason", "plan_gleason_baselines",
                                           "fixmatch_plus", "votematch", "votematch_paperlike"],
                    help="paperproto: only Batch 15 (D48) with its own pre and post jobs; plan: only Batch 16 (D49); "
                         "sampling: only Batch 17 (D50); next: the parts of NEXT_PARTS in order (Batch 18 onwards); "
                         "plan_paperlike_gleason / plan_gleason_baselines: the parts of PLAN_PAPERLIKE_GLEASON_PARTS / PLAN_GLEASON_BASELINES_PARTS in order (D55 / D56); "
                         "fixmatch_plus: the parts of FMPLUS_PARTS in order (D57, additional experiment)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stop-after", metavar="HH:MM", help="start no training job after this clock time (same day); "
                    "post jobs still run")
    args = ap.parse_args()
    if not args.dry_run:
        start_thermal()
    if args.only in PART_LISTS:
        return run_next(args)
    if args.only == "paperproto":
        queue, pre, post = paperproto_jobs(), paperproto_pre(), paperproto_post()
    elif args.only == "plan":
        queue, pre, post = plan_jobs(), [], plan_post()
    elif args.only == "sampling":
        queue, pre, post = sampling_jobs(), [], sampling_post()
    else:
        queue = [j for j in build_queue() if args.only in (None, j["root"])] if args.only != "post" else []
        pre = pre_jobs() if args.only is None else []
        post = post_jobs() if args.only in (None, "post") else []
    execute(queue, pre, post, args)
    if not args.dry_run:
        print("queue finished", flush=True)


if __name__ == "__main__":
    main()
