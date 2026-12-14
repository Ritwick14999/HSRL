"""D61 (VoteMatch on the paper-like protocol) and D62 (robustness to synthetic shifts): additional experiments kept
separate from the extension plan. CPU only; trains nothing and loads no model."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rq = _load("rq_d61", "scripts/run_queue.py")
rob = _load("rob_d62", "analysis/robustness_check.py")
vmrs = _load("vmrs_d61", "analysis/votematch_paperlike_check.py")


def _flat(d, p=""):
    out = {}
    for k, v in d.items():
        out.update(_flat(v, f"{p}{k}.") if isinstance(v, dict) else {p + k: v})
    return out


# ------------------------------------------------------------------------------------------------ D61
def test_votematch_paperlike_jobs():
    jobs = rq.votematch_paperlike_jobs()
    assert [j["name"] for j in jobs] == [f"f{k}s{k}_vm_soft_rs" for k in range(5)]
    for k, j in enumerate(jobs):
        assert j["root"] == "votematch" and j["config"] == "configs/votematch_mhist.yaml"
        assert {"fixmatch.targets=soft", "data.labelled_pct=10allrs", f"seed={k}", f"data.fold={k}"} <= set(j["args"])
        assert not any("uncertain_weight" in a for a in j["args"])                  # vm_soft: the term stays off
    assert rq.PART_LISTS["votematch_paperlike"] == "VMRS_PARTS" and rq.VMRS_PARTS == ["votematch_paperlike", "votematch_paperlike_retry"]
    assert not any(j["root"] != "votematch" for j in jobs)                          # nothing in a plan folder


def test_votematch_paperlike_differs_from_fixmatch_plus_rs_only_in_targets():
    saved = ROOT / "results/fixmatch_plus/f0s0_fm_ema_cos_da_long_rs/config.yaml"
    if not saved.exists():
        pytest.skip("D57 run folder not present")
    from hsrl.utils import load_config
    a = _flat(load_config(ROOT / "configs/votematch_mhist.yaml", rq.votematch_paperlike_jobs()[0]["args"]))
    b = _flat(yaml.safe_load(open(saved)))
    diff = {k for k in set(a) | set(b) if a.get(k, "<none>") != b.get(k, "<none>")}
    assert diff == {"fixmatch.targets", "fixmatch.uncertain_weight", "results_root", "run_name"}
    assert a["fixmatch.targets"] == "soft" and b["fixmatch.targets"] == "hard"
    assert a["fixmatch.uncertain_weight"] == 0.0                                   # off; absent in D57 = off


def test_paper_reading_words():
    mk = lambda accs: pd.DataFrame({"method": "vm_soft_rs", "draw": range(5), "acc": accs})  # noqa: E731
    assert vmrs.paper_reading(mk([87.5, 87.3, 87.0, 86.9, 87.4]))[0] == "clearly above"
    assert vmrs.paper_reading(mk([86.5, 86.0, 86.9, 85.8, 86.6]))[0] == "level with"
    assert vmrs.paper_reading(mk([84.0, 84.5, 84.9, 83.8, 84.2]))[0] == "below"
    assert vmrs.paper_reading(mk([89.0, 89.0, 85.0, 86.0, 88.0]))[0] == "above"    # mean 87.4, 3/5 above
    assert vmrs.paper_reading(mk([87.0, 87.0, 87.0, 87.0, np.nan]))[0] == "incomplete"


def test_votematch_paperlike_rule():
    R = pd.DataFrame([{"method": m, "draw": k, "acc": 85.0 + (1.2 if m == "vm_soft_rs" and k < 4 else 0)}
                      for m in ("vm_soft_rs", "fixmatch_plus_rs") for k in range(5)])
    r = vmrs.reading(R, "vm_soft_rs", "fixmatch_plus_rs", "acc", "V1")
    assert r["higher"] == "4/5" and r["mean"] == 0.96 and r["verdict"] == "no"    # 4/5 but mean below +1.0
    R.loc[(R.method == "vm_soft_rs") & (R.draw == 0), "acc"] += 0.5
    assert vmrs.reading(R, "vm_soft_rs", "fixmatch_plus_rs", "acc", "V1")["verdict"] == "PASS"


# ------------------------------------------------------------------------------------------------ D62
def _tissue(seed=0, size=64):
    rng = np.random.default_rng(seed)
    return np.clip(rng.normal([180, 120, 170], 30, (size, size, 3)), 20, 250).astype(np.uint8)


def test_hed_round_trip():
    img = _tissue()
    assert np.array_equal(rob.hed2rgb(rob.rgb2hed(img)), img)
    f = ROOT / "data/mhist/images/MHIST_aaa.png"
    if f.exists():                                              # a real H&E tile, background included
        real = rob.load_rgb(f)
        assert np.array_equal(rob.hed2rgb(rob.rgb2hed(real)), real)


def test_conditions_and_severities():
    assert rob.CONDITIONS[0] == "clean" and len(rob.SHIFTED) == 9
    assert rob.SEVERITY["stain"] == sorted(rob.SEVERITY["stain"])
    assert rob.SEVERITY["blur"] == sorted(rob.SEVERITY["blur"])
    assert [b for b, _ in rob.SEVERITY["colour"]] == sorted(b for b, _ in rob.SEVERITY["colour"])


def test_corruptions_are_deterministic_and_model_free():
    img = _tissue(1)
    assert np.array_equal(rob.corrupt(img, "clean", "MHIST_x"), img)
    outs = {}
    for c in rob.SHIFTED:
        a, b = rob.corrupt(img, c, "MHIST_x"), rob.corrupt(img, c, "MHIST_x")
        assert a.dtype == np.uint8 and a.shape == img.shape and np.array_equal(a, b)   # same for every model and rerun
        assert not np.array_equal(a, img)
        outs[c] = a
    assert not np.array_equal(rob.corrupt(img, "stain_2", "MHIST_x"), rob.corrupt(img, "stain_2", "MHIST_y"))
    for fam in ("stain", "colour", "blur"):                     # stronger level -> further from the clean image
        d = [np.abs(outs[f"{fam}_{i}"].astype(float) - img).mean() for i in (1, 2, 3)]
        assert d[0] < d[1] < d[2], (fam, d)


def test_input_matches_the_eval_transform():
    from PIL import Image

    from hsrl.data.base import build_transforms
    from hsrl.utils import load_config
    aug = load_config(ROOT / "configs/votematch_mhist.yaml")["augment"]
    img = _tissue(2, 224)
    ref = build_transforms(aug, False)(Image.fromarray(img))
    ours = rob.to_input(img[None])[0]
    assert ours.shape == ref.shape and float((ours - ref).abs().max()) < 1e-6


def test_runs_are_the_official_split_models():
    assert set(rob.RUNS) == {"vm_soft", "vm_full", "fixmatch_plus", "fixmatch", "supervised_soft", "supervised",
                             "hsrl_soft", "hsrl"}
    assert not any(r.endswith("_rs") for m in rob.RUNS for _, r in rob.RUNS[m][0])
    assert ("vm_soft", "fixmatch_plus", "primary") in rob.PAIRS


def _fake_draws(drop_soft, drop_hard, nll_soft, nll_hard):
    rows = []
    for a, b in (("vm_soft", "fixmatch_plus"), ("supervised_soft", "supervised"), ("hsrl_soft", "hsrl")):
        for k in range(10):
            rows += [{"method": a, "draw": k, "clean_bal": 80, "shift_bal": 80 - drop_soft[k], "drop_bal": drop_soft[k],
                      "shift_nll": nll_soft},
                     {"method": b, "draw": k, "clean_bal": 80, "shift_bal": 80 - drop_hard[k], "drop_bal": drop_hard[k],
                      "shift_nll": nll_hard}]
    return pd.DataFrame(rows)


def test_readings_and_verdict():
    D = _fake_draws([2.0] * 9 + [6.0], [4.0] * 10, 0.40, 0.45)       # drop 1.6 smaller on average, smaller in 9/10
    R = rob.readings(D)
    P = R[R.role == "primary"].set_index("reading")
    assert P.loc["R1 robustness (drop in BA)", "verdict"] == "PASS"
    assert P.loc["R2 shifted BA", "verdict"] == "PASS"
    assert P.loc["R3 shifted NLL", "verdict"] == "PASS"
    assert rob.peterson_verdict(R).startswith("supported")
    D2 = _fake_draws([4.0] * 10, [4.0] * 10, 0.45, 0.45)
    assert rob.peterson_verdict(rob.readings(D2)).startswith("not supported")
    assert rob.peterson_verdict(rob.readings(D[D.draw < 9])) == "incomplete"
