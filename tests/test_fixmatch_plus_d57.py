"""D57 (additional experiment, FixMatch+): the new options are off by default and D53's configuration is unchanged,
each option does what it says, the queue holds the pre-registered runs in a separate folder, and the selection reads
validation only. CPU only, no training."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rq", ROOT / "scripts" / "run_queue.py")
rq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rq)
spec2 = importlib.util.spec_from_file_location("fpc", ROOT / "analysis" / "fixmatch_plus_check.py")
fpc = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(fpc)

from hsrl.fixmatch import EMA, DistAlign, cosine_factor, labelled_prior  # noqa: E402
from hsrl.utils import load_config  # noqa: E402


def cfg_of(job):
    return load_config(ROOT / job["config"], job["args"])


def test_plus_config_equals_d53_with_options_off():
    d53 = load_config(ROOT / "configs/fixmatch_mhist.yaml")
    plus = load_config(ROOT / "configs/fixmatch_plus_mhist.yaml")
    new = {"ema_decay": 0.0, "schedule": "constant", "dist_align": False, "dist_align_window": 32}
    assert {k: plus["fixmatch"][k] for k in new} == new
    assert {k: v for k, v in plus["fixmatch"].items() if k not in new} == d53["fixmatch"]
    assert {k: v for k, v in plus.items() if k != "fixmatch"} == {k: v for k, v in d53.items() if k != "fixmatch"}
    assert not any(k in d53["fixmatch"] for k in new)        # D53's own config file was not touched


def test_cosine_factor():
    assert cosine_factor(0, 1800) == 1.0
    assert cosine_factor(1800, 1800) == pytest.approx(np.cos(7 * np.pi / 16))      # ~0.195 at the end, as FixMatch
    assert all(cosine_factor(k, 100) > cosine_factor(k + 1, 100) for k in range(100))


def test_ema_update():
    m = nn.Sequential(nn.Linear(2, 2), nn.BatchNorm1d(2))
    e = EMA(m, 0.9)
    w0 = e.model[0].weight.clone()
    with torch.no_grad():
        m[0].weight.add_(1.0)
        m[1].running_mean.fill_(3.0)
    e.update(m)
    assert torch.allclose(e.model[0].weight, 0.9 * w0 + 0.1 * m[0].weight)
    assert torch.equal(e.model[1].running_mean, m[1].running_mean)                  # buffers copied
    assert not any(p.requires_grad for p in e.model.parameters())


def test_dist_align_moves_towards_prior():
    da = DistAlign([0.4, 0.6], window=4)
    p = torch.tensor([[0.8, 0.2], [0.7, 0.3], [0.6, 0.4]])          # the model under-predicts class 1
    q = da(p)
    assert torch.allclose(q.sum(1), torch.ones(3))
    assert (q[:, 1] > p[:, 1]).all()
    for _ in range(10):
        da(p)
    assert len(da.hist) == 4


def test_prior_from_labelled_votes_only():
    lab = pd.DataFrame({"label": [0, 1, 1, 0], "q": [0.0, 1.0, 5 / 7, 2 / 7]})
    assert labelled_prior(lab, 2) == pytest.approx([1 - lab.q.mean(), lab.q.mean()])


def test_queue_parts_and_separate_folder():
    assert rq.PART_LISTS["fixmatch_plus"] == "FMPLUS_PARTS"
    assert rq.FMPLUS_PARTS == ["fmplus_select", "fmplus_confirm", "fmplus_select_retry", "fmplus_confirm_retry"]
    sel = rq.fmplus_select_jobs()
    assert len(sel) == 20 and len({j["name"] for j in sel}) == 20 and {j["root"] for j in sel} == {"fixmatch_plus"}
    want = {"fm_ema": (0.999, "constant", False, 1800), "fm_ema_cos": (0.999, "cosine", False, 1800),
            "fm_ema_cos_da": (0.999, "cosine", True, 1800), "fm_ema_cos_da_long": (0.999, "cosine", True, 3600)}
    for j in sel:
        c = cfg_of(j)
        f = c["fixmatch"]
        assert (f["ema_decay"], f["schedule"], f["dist_align"], f["steps"]) == want[j["name"].split("_", 1)[1]]
        assert c["method"] == "fixmatch" and c["data"]["dataset"] == "mhist" and c["data"]["fold"] == c["seed"] < 5
        assert c["data"].get("labelled_pct", 10) == 10 and f["mu"] == 1 and f["tau"] == 0.95 and f["targets"] == "hard"


def test_confirm_jobs_follow_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(rq, "FMP_SELECTED", tmp_path / "selected.json")
    assert rq.fmplus_confirm_jobs() == []                                            # nothing chosen yet
    json.dump({"cfg": "fm_default"}, open(tmp_path / "selected.json", "w"))
    assert rq.fmplus_confirm_jobs() == []                                            # D53 / D55 already cover it
    json.dump({"cfg": "fm_ema_cos"}, open(tmp_path / "selected.json", "w"))
    jobs = rq.fmplus_confirm_jobs()
    assert [j["name"] for j in jobs] == [f"f{k}s{k}_fm_ema_cos" for k in range(5, 10)] + \
        [f"f{k}s{k}_fm_ema_cos_rs" for k in range(5)]
    rs = [cfg_of(j) for j in jobs[5:]]
    assert all(c["data"]["labelled_pct"] == "10allrs" and c["fixmatch"]["schedule"] == "cosine" for c in rs)


def test_selection_rule_prefers_simpler_within_margin():
    assert fpc.select({"fm_default": 80.0, "fm_ema": 80.9, "fm_ema_cos": 81.0}) == "fm_ema"
    assert fpc.select({"fm_default": 80.8, "fm_ema": 80.9, "fm_ema_cos": 81.0}) == "fm_default"
    assert fpc.select({"fm_default": 79.0, "fm_ema_cos_da_long": 81.0, "fm_ema": 80.0}) == "fm_ema_cos_da_long"


def test_selection_reads_validation_only(tmp_path):
    d = tmp_path / "run"
    d.mkdir()
    json.dump({"eval_fixmatch": {"val": {"overall": {"bal_acc": 0.8}}, "test": {"overall": {"bal_acc": 0.1}}}},
              open(d / "metrics.json", "w"))
    assert fpc.val_bal(d) == pytest.approx(80.0)
    src = (ROOT / "analysis/fixmatch_plus_check.py").read_text(encoding="utf-8")
    sel_src = src[src.index("def val_bal"):src.index("def score")]          # val_bal, select, run_select
    assert '["test"]' not in sel_src and "'test'" not in sel_src and "preds_" not in sel_src


def test_release_loaders_closes_generators():
    from torch.utils.data import DataLoader
    from hsrl.fixmatch import _cycle, release_loaders
    dl = DataLoader(list(range(8)), batch_size=2)          # num_workers=0: no worker processes in the test
    g = _cycle(dl)
    next(g)
    release_loaders([g], [dl])
    with pytest.raises(StopIteration):
        next(g)
    assert dl._iterator is None
