"""D56: the queued Gleason jobs are the pre-registered ones, they share every setting with the matched
reference except the Stage I loss, and every new loss runs (forward + backward, CPU) on real Gleason labelled votes."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
import torch.nn.functional as F
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rq", ROOT / "scripts" / "run_queue.py")
rq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rq)

from hsrl.losses import build_structural_loss  # noqa: E402
from hsrl.mining import mine_tuples  # noqa: E402
from hsrl.utils import load_config  # noqa: E402

ALL = [j for k in rq.N2_CFGS for j in rq.plan_gleason_baselines_jobs(k)]
DATA = ROOT / "data/processed/gleason/p512/labels_benign-drop"
REF = ROOT / "results/gleason_ext/f0s0_supported_linked/config.yaml"


def cfg_of(job):
    return load_config(ROOT / job["config"], job["args"])


def test_parts_and_counts():
    assert rq.PLAN_GLEASON_BASELINES_PARTS == ["gleason_controls", "gleason_baselines", "gleason_interval", "gleason_joint", "plan_gleason_baselines_retry"]
    assert rq.PART_LISTS["plan_gleason_baselines"] == "PLAN_GLEASON_BASELINES_PARTS" and all(p in rq.PARTS for p in rq.PLAN_GLEASON_BASELINES_PARTS)
    assert [len(rq.plan_gleason_baselines_jobs(k)) for k in rq.N2_CFGS] == [30, 30, 15, 30]
    names = [j["name"] for j in ALL]
    assert len(names) == len(set(names)) == 105
    assert len(rq.PARTS["plan_gleason_baselines_retry"][0]()) == 105
    assert {(c["data"]["fold"], c["seed"]) for c in map(cfg_of, ALL)} == {(f, s) for f in range(3) for s in range(5)}


def test_designed_settings():
    want = {"supported_random_linked": ("supported", "random", "linked"),
            "supported_conf_linked": ("supported", "confidence", "linked"),
            "agree_weighted": ("agree_weighted", None, "linked"), "inml": ("inml", None, "linked"),
            "interval_linked": ("interval", None, "linked"), "worstcase_counts": ("interval_worstcase", None, "counts_only"),
            "joint_relax_counts": ("joint", None, "counts_only")}
    for j in ALL:
        c = cfg_of(j)
        loss, sel, mode = want[j["name"].split("_", 1)[1]]
        assert c["method"] == "hsrl" and c["stage2"]["targets"] == "soft" and c["data"]["vote_mode"] == mode
        assert c["stage1"]["loss"] == loss and c["data"]["vote_seed"] == c["seed"]
        if sel:
            assert c["stage1"]["select"] == sel
        if loss == "joint":
            assert c["stage1"]["joint_model"] == "relax"      # exact needs a common reader panel; Gleason has 3-6 readers


@pytest.mark.skipif(not REF.exists(), reason="Batch 11 run folders not present")
def test_matched_to_reference_except_stage1_loss():
    old = yaml.safe_load(open(REF))
    free = {("stage1", k) for k in ("loss", "select", "joint_model")} | {("data", "vote_mode"), ("data", "vote_seed"),
                                                                           ("data", "fold")}
    for j in ALL:
        c = cfg_of(j)
        for sec in ("model", "augment", "stage1", "stage2", "stage3", "data"):
            for k, v in old[sec].items():
                if (sec, k) not in free:
                    assert c[sec][k] == v, (j["name"], sec, k)


@pytest.mark.skipif(not DATA.exists(), reason="Gleason label set not built")
@pytest.mark.parametrize("cfg_name", sorted({j["name"].split("_", 1)[1] for j in ALL}))
def test_loss_runs_on_real_gleason_votes(cfg_name):
    from hsrl.data import load_dataset
    from hsrl.stages import labelled_votes, tuple_votes
    c = cfg_of(next(j for j in ALL if j["name"] == f"f0s0_{cfg_name}"))
    d = load_dataset(c["data"])
    votes = labelled_votes(SimpleNamespace(data=d, cfg=c))     # labelled training patches only (LEAKAGE RULE)
    rng = np.random.default_rng(0)
    lab = d.labelled.label.to_numpy()
    bidx = np.concatenate([rng.choice(np.flatnonzero(lab == k), 16, replace=False) for k in (0, 1)])
    y = torch.as_tensor(lab[bidx])
    z0 = torch.randn(32, 128, generator=torch.Generator().manual_seed(0), requires_grad=True)
    z = F.normalize(z0, dim=1)
    tuples = mine_tuples(z, y, c["stage1"].get("conf_rule", "second_nearest"), torch.Generator().manual_seed(0))
    meta = {"labels": y, **tuple_votes(votes, bidx, tuples, torch.device("cpu")), "gen": torch.Generator().manual_seed(1)}
    fn = build_structural_loss(c["stage1"])
    assert getattr(fn, "needs_votes", False)
    loss, lg = fn(z, tuples, meta)
    loss.backward()
    assert torch.isfinite(loss) and torch.isfinite(z0.grad).all() and z0.grad.abs().sum() > 0
    if c["stage1"]["loss"] == "supported":      # matched controls keep exactly as many hinges per term as certified
        for k in (1, 2, 3):
            assert lg[f"kept{k}"].sum() == lg[f"cert{k}"].sum()
