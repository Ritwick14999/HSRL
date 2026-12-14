"""D58 (additional analysis, no training): the TTA views, the validation-only threshold and temperature, the vote
splits and the run list. CPU only; loads no model and runs no inference."""
import importlib.util
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phc", ROOT / "analysis" / "posthoc_check.py")
phc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phc)


def test_dihedral_views():
    x = torch.arange(2 * 3 * 4 * 4, dtype=torch.float32).reshape(2, 3, 4, 4)
    v = phc.dihedral_views(x)
    assert len(v) == 8 and torch.equal(v[0], x)
    assert len({tuple(t[0, 0].flatten().tolist()) for t in v}) == 8          # all 8 views differ on a generic image
    assert all(t.shape == x.shape for t in v)


def test_threshold_and_temperature_use_validation_inputs_only():
    rng = np.random.default_rng(0)
    y = (rng.random(400) < 0.3).astype(int)
    p = np.clip(0.25 + 0.4 * y + 0.2 * rng.standard_normal(400), 0.01, 0.99)    # the model under-calls class 1
    t = phc.val_threshold(p, y)
    assert 0.05 <= t < 0.5
    assert phc.scores(p, y, y.astype(float), t)["bal"] >= phc.scores(p, y, y.astype(float), 0.5)["bal"]
    sharp = np.where(y == 1, 0.999, 0.001)
    sharp[:40] = 1 - sharp[:40]                                                    # overconfident and 10% wrong
    assert phc.val_temperature(sharp, y) > 1.0
    src = (ROOT / "analysis/posthoc_check.py").read_text(encoding="utf-8")
    body = src[src.index("def val_threshold"):src.index("def load_preds")]
    assert "test" not in body                                                      # choice functions never see test


def test_margin_labels():
    assert phc.margin_label(np.array([7, 0, 6, 1, 4, 3, 5]), np.full(7, 7)) == \
        ["7-0", "7-0", "6-1", "6-1", "4-3", "4-3", "5-2"]


def test_run_list_finds_every_saved_model():
    n = {m: sum(phc.run_dir(m, k) is not None for k in phc.draws_of(m)) for m in phc.RUNS}
    assert n == {"fixmatch_plus": 10, "fixmatch": 10, "hsrl_soft": 10, "hsrl": 10, "supervised_soft": 10,
                 "interval": 10, "fixmatch_plus_rs": 5, "fixmatch_rs": 5, "hsrl_rs": 5}
    assert all(phc.tta_dir(m, 0).is_relative_to(ROOT / "results" / "posthoc") for m in phc.RUNS)   # never the run folder


def test_judge_rule_and_incomplete():
    import pandas as pd
    R = pd.DataFrame({"method": ["a"] * 10, "draw": range(10), "x": [81.0] * 8 + [79.0, 79.5], "y": [79.5] * 10})
    assert phc.judge(R, "a", "x", "a", "y", list(range(10)), 8, "t")["verdict"] == "PASS"      # +1.1, 8/10
    R.loc[7, "x"] = 79.0
    assert phc.judge(R, "a", "x", "a", "y", list(range(10)), 8, "t")["verdict"] == "no"        # 7/10
    assert phc.judge(R, "a", "missing", "a", "y", list(range(10)), 8, "t")["verdict"] == "incomplete"
