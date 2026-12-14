"""D59 (additional experiment, VoteMatch): the config is D57's chosen FixMatch+ with the new option off, the
unsure-image term does what it says, the queue holds the pre-registered runs in their own folder, and the readings
apply the pre-registered rules. CPU only, no training."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rq", ROOT / "scripts" / "run_queue.py")
rq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rq)
spec2 = importlib.util.spec_from_file_location("vmc", ROOT / "analysis" / "votematch_check.py")
vmc = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(vmc)

from hsrl.fixmatch import uncertain_consistency  # noqa: E402
from hsrl.utils import load_config  # noqa: E402


def cfg_of(job):
    return load_config(ROOT / job["config"], job["args"])


def test_config_is_d57_chosen_fixmatch_plus():
    vm = load_config(ROOT / "configs/votematch_mhist.yaml")
    fmp = load_config(ROOT / rq.FMP_CONFIG, rq.FMPLUS_CFGS["fm_ema_cos_da_long"])
    assert vm["fixmatch"].pop("uncertain_weight") == 0.0
    assert vm == fmp
    assert "uncertain_weight" not in load_config(ROOT / "configs/fixmatch_plus_mhist.yaml")["fixmatch"]


def test_uncertain_consistency():
    torch.manual_seed(0)
    logits_s = torch.randn(6, 2, requires_grad=True)
    p_w = torch.softmax(torch.randn(6, 2), 1)
    assert uncertain_consistency(logits_s, p_w, torch.ones(6)).item() == 0.0          # confident images: FixMatch's job
    same = uncertain_consistency(torch.log(p_w), p_w, torch.zeros(6)).item()
    assert abs(same) < 1e-6                                                             # same answer on both views: 0
    loss = uncertain_consistency(logits_s, p_w, torch.zeros(6))
    assert loss.item() > 0
    loss.backward()
    assert logits_s.grad is not None and logits_s.grad.abs().sum() > 0


def test_queue_jobs():
    assert rq.PART_LISTS["votematch"] == "VM_PARTS" and rq.VM_PARTS == ["votematch", "votematch_retry"]
    jobs = rq.votematch_jobs()
    assert len(jobs) == 20 and {j["root"] for j in jobs} == {"votematch"}
    for j in jobs:
        c, f = cfg_of(j), cfg_of(j)["fixmatch"]
        k = c["seed"]
        assert c["data"]["fold"] == k < 10 and c["data"].get("labelled_pct", 10) == 10 and c["method"] == "fixmatch"
        assert (f["ema_decay"], f["schedule"], f["dist_align"], f["steps"], f["targets"]) == (0.999, "cosine", True, 3600, "soft")
        assert f["uncertain_weight"] == (1.0 if j["name"].endswith("vm_full") else 0.0)


def test_readings_rules():
    R = pd.DataFrame([{"method": m, "draw": k, "bal": b, "soft_brier": s} for k in range(10) for m, b, s in
                      (("vm_full", 80.0 - 0.3, 0.090 if k < 8 else 0.12), ("fixmatch_plus", 80.0, 0.109))])
    assert vmc.reading(R, "vm_full", "fixmatch_plus", "bal", "noninf", "h1")["verdict"] == "PASS"     # −0.3 ≥ −0.5
    assert vmc.reading(R, "vm_full", "fixmatch_plus", "bal", "gain", "h3")["verdict"] == "no"
    r = vmc.reading(R, "vm_full", "fixmatch_plus", "soft_brier", "brier", "h2")                        # lower 8/10
    assert r["better"] == "8/10" and r["verdict"] == "PASS"
    assert vmc.reading(R, "vm_soft", "fixmatch_plus", "bal", "noninf", "x")["verdict"] == "incomplete"


def test_score_on_a_tiny_table(tmp_path):
    lab = pd.DataFrame({"patch_id": list("abcd"), "majority_label": [1, 0, 1, 0], "n_readers": 7,
                        "votes_g4": [7, 0, 4, 3]}).set_index("patch_id")
    f = tmp_path / "p.csv"
    pd.DataFrame({"patch_id": list("abcd"), "prob_1": [0.9, 0.2, 0.6, 0.45]}).to_csv(f, index=False)
    s = vmc.score(f, lab)
    assert s["acc"] == 100 and s["bal"] == 100 and np.isclose(s["conf_43"], 100 * (0.6 + 0.55) / 2)
