"""D55: the queued jobs are the pre-registered ones, their configs load, Stage I reuse is legal, and the new
Gleason linkage seeds use exactly the settings of Batch 11's seeds 0-1."""
import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rq", ROOT / "scripts" / "run_queue.py")
rq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rq)

from hsrl.losses import SupportedOrderingLoss  # noqa: E402
from hsrl.utils import load_config  # noqa: E402


def cfg_of(job):
    return load_config(ROOT / job["config"], job["args"])


def test_parts_registered_and_counts():
    assert rq.PLAN_PAPERLIKE_GLEASON_PARTS == ["paperlike", "linkage5", "gleason_drop", "plan_paperlike_gleason_retry"]
    assert all(p in rq.PARTS for p in rq.PLAN_PAPERLIKE_GLEASON_PARTS)
    assert rq.PART_LISTS["next"] == "NEXT_PARTS" and rq.PART_LISTS["plan_paperlike_gleason"] == "PLAN_PAPERLIKE_GLEASON_PARTS"
    assert len(rq.paperlike_jobs()) == 25 and len(rq.linkage5_jobs()) == 27 and len(rq.gleason_drop_jobs()) == 30
    names = [(j["root"], j["name"]) for j in rq.PARTS["plan_paperlike_gleason_retry"][0]()]
    assert len(names) == len(set(names)) == 82


def test_paperlike_configs():
    for j in rq.paperlike_jobs():
        c = cfg_of(j)
        assert c["data"]["labelled_pct"] == "10allrs" and c["data"]["fold"] == c["seed"]
        if j["name"].endswith("fixmatch_rs"):
            assert c["method"] == "fixmatch" and c["fixmatch"]["steps"] == 1800 and c["fixmatch"]["mu"] == 1
        elif "supervised" in j["name"]:
            assert c["method"] == "supervised" and c["supervised"]["targets"] == "soft"
        else:
            assert c["method"] == "hsrl" and c["stage2"]["targets"] == "soft"
            assert c["stage1"]["loss"] == {"hsrl_soft_rs": "hsrl", "supported_rs": "supported",
                                           "interval_rs": "interval"}[j["name"].split("_", 1)[1]]
            assert c["stage3"].get("tau", 0.85) == 0.85


@pytest.mark.skipif(not (ROOT / "results/mhist_paperproto/f0s0_hsrl_rs/model_stage1.pt").exists(),
                    reason="Batch 15 run folders not present")
def test_hsrl_soft_rs_reuse_is_legal():
    import hsrl.train as tr
    for j in rq.paperlike_jobs():
        if not j["name"].endswith("hsrl_soft_rs"):
            continue
        c = cfg_of(j)
        src = ROOT / c["stage1"]["reuse_from"]
        assert (src / "model_stage1.pt").exists()
        sc = yaml.safe_load(open(src / "config.yaml"))
        strip = lambda d: {k: v for k, v in d.items() if k != "reuse_from"}
        assert sc["seed"] == c["seed"] and sc["model"] == c["model"] and sc["augment"] == c["augment"]
        assert strip(sc["stage1"]) == strip(c["stage1"])
        assert all(sc["data"].get(k) == c["data"].get(k) for k in tr.STAGE1_DATA_KEYS)


@pytest.mark.skipif(not (ROOT / "results/gleason_ext/f0s0_supported_linked/config.yaml").exists(),
                    reason="Batch 11 run folders not present")
def test_linkage5_matches_batch11():
    for j in rq.linkage5_jobs():
        c = cfg_of(j)
        assert c["seed"] in (2, 3, 4) and c["data"]["vote_seed"] == c["seed"]
        old = yaml.safe_load(open(ROOT / f"results/gleason_ext/f{c['data']['fold']}s0_{j['name'].split('_', 1)[1]}/config.yaml"))
        for sec in ("model", "augment", "stage1", "stage2", "stage3", "data"):
            for k, v in old[sec].items():
                if (sec, k) != ("data", "vote_seed"):
                    assert c[sec][k] == v, (j["name"], sec, k)


def test_gleason_drop_configs():
    for j in rq.gleason_drop_jobs():
        c = cfg_of(j)
        assert c["stage1"]["loss"] == "supported" and c["data"]["vote_mode"] == "linked"
        assert c["stage2"]["targets"] == "soft"
        assert c["stage1"]["select"] == ("not_contradicted" if "contradicted" in j["name"] else "random_drop")
        assert c["stage1"]["select"] in SupportedOrderingLoss.SELECTS

