"""Tests for thermal-aware execution (hsrl/thermal.py) with simulated sensors. No GPU needed; nothing really sleeps."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

from hsrl.thermal import DEFAULTS, NullGuard, ThermalGuard, load_thermal_config, make_guard, merge


class FakeSensor:
    kind, note = "fake", ""

    def power_limit(self, watts):
        return "unsupported (fake)", None

    def restore_power_limit(self, old):
        pass


class FakeMonitor:
    """temps() returns the next (gpu, cpu) pair from a list (the last one repeats)."""

    def __init__(self, seq):
        self.seq, self.i = list(seq), 0
        self.gpu, self.cpu = FakeSensor(), FakeSensor()
        self.stage, self.step, self.state, self.action, self.pause_s, self.logged = "", 0, "ok", "", 0.0, []

    def temps(self):
        v = self.seq[min(self.i, len(self.seq) - 1)]
        self.i += 1
        return v

    def write_log(self, action=None):
        self.logged.append(action)

    def close(self):
        pass


class Clock:
    def __init__(self):
        self.t, self.sleeps = 0.0, []

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s

    def __call__(self):
        return self.t


def guard(seq, tmp_path, **cfg):
    clock = Clock()
    g = ThermalGuard(merge(DEFAULTS, cfg), stop_file=tmp_path / "STOP", monitor=FakeMonitor(seq), sleep=clock.sleep,
                     clock=clock)
    return g, clock


def test_no_action_below_target(tmp_path):
    g, clock = guard([(60.0, 65.0)], tmp_path)
    for _ in range(5):
        g.step("s")
    assert clock.sleeps == [] and g.stats["n_cooldowns"] == 0 and g.mon.state == "ok"


def test_pause_grows_with_temperature(tmp_path):
    pauses = {}
    for t in (76.25, 77.5, 79.0):
        g, clock = guard([(t, None)], tmp_path, gpu={"target_c": 75.0}, pacing={"max_pause": 1.0})   # optional mode
        g.step_ema, g.t_last = 2.0, None            # step time 2 s; no new measurement on this call
        g.step("s")
        pauses[t] = clock.sleeps[0]
    assert pauses[76.25] == pytest.approx(0.5) and pauses[77.5] == pytest.approx(1.0) and pauses[79.0] == pytest.approx(1.6)


def test_cooldown_waits_for_resume_threshold_then_continues(tmp_path):
    seq = [(81.0, 60.0), (78.0, 60.0), (76.0, 60.0), (75.0, 60.0), (60.0, 60.0)]
    g, clock = guard(seq, tmp_path)
    g.step("stage3")
    assert g.stats["n_cooldowns"] == 1 and clock.sleeps == [2.0, 2.0, 2.0]      # 78, 76 too warm; 75 = resume
    assert g.stats["events"][0]["kind"] == "cooldown" and g.mon.state == "ok"
    assert not (tmp_path / "STOP").exists()
    g.step("stage3")                                                            # 60 C: back to normal
    assert g.stats["n_cooldowns"] == 1


def test_cpu_alone_triggers_and_unavailable_gpu_is_ignored(tmp_path):
    g, clock = guard([(None, 86.0), (None, 79.0)], tmp_path)
    g.step("s")
    assert g.stats["n_cooldowns"] == 1 and clock.sleeps == [2.0]


def test_no_sensors_means_no_action(tmp_path):
    g, clock = guard([(None, None)], tmp_path)
    g.step_ema = 1.0
    for _ in range(3):
        g.step("s")
    assert clock.sleeps == [] and g.stats["n_cooldowns"] == 0


def test_emergency_creates_stop_file(tmp_path):
    g, clock = guard([(86.0, 60.0), (65.0, 60.0)], tmp_path)
    g.step("s")
    assert (tmp_path / "STOP").exists() and g.stats["emergency"] and g.stats["n_cooldowns"] == 1


def test_cooldown_gives_up_after_max_wait(tmp_path):
    g, clock = guard([(82.0, 60.0)], tmp_path, cooldown={"check_s": 10.0, "max_wait_s": 60.0, "empty_cache": False})
    g.step("s")
    assert clock.t == pytest.approx(60.0) and g.stats["n_cooldowns"] == 1


def test_forced_test_cooldowns(tmp_path):
    g, clock = guard([(50.0, 50.0)], tmp_path, debug_force_cooldown_steps=[2], debug_force_cooldown_s=4.0)
    for _ in range(3):
        g.step("s")
    assert g.stats["n_cooldowns"] == 1 and g.stats["events"][0]["step"] == 2 and sum(clock.sleeps) == pytest.approx(4.0)


def test_no_slowdown_below_the_limits(tmp_path):
    """Default setting: GPU up to 79 C and CPU up to 84 C cause no pause at all."""
    g, clock = guard([(79.0, 84.0)], tmp_path)
    g.step_ema = 1.0
    for _ in range(5):
        g.step("s")
    assert clock.sleeps == [] and g.stats["n_paced_steps"] == 0 and g.stats["n_cooldowns"] == 0


def test_config_and_disable(tmp_path):
    cfg = load_thermal_config({"thermal": {"gpu": {"target_c": 70}}})
    assert cfg["gpu"]["target_c"] == 70 and cfg["gpu"]["hard_c"] == 80 and cfg["cpu"]["resume_c"] == 80
    assert isinstance(make_guard({"thermal": {"enabled": False}}), NullGuard)
    file_cfg = load_thermal_config()
    assert file_cfg["gpu"]["hard_c"] == 80 and file_cfg["gpu"]["target_c"] == 80 and file_cfg["gpu"]["resume_c"] == 75
    assert file_cfg["cpu"]["hard_c"] == 85 and file_cfg["cpu"]["target_c"] == 85 and file_cfg["cpu"]["resume_c"] == 80
    # enabled: the current choice (false since 2026-11-14), not checked here
    assert file_cfg["pacing"]["max_pause"] == 0 and file_cfg["gpu_power_limit_w"] is None
    skip = ("debug_force_cooldown_steps", "enabled")
    assert {k: v for k, v in file_cfg.items() if k not in skip} ==         {k: v for k, v in DEFAULTS.items() if k not in skip}   # file and code defaults agree


def test_entry_points_import():
    """Every module the queue runs must at least import (a syntax error in hsrl/train.py once slipped past the suite)."""
    import importlib
    for m in ("hsrl.train", "hsrl.stages", "hsrl.readers", "hsrl.fixmatch", "hsrl.pilot_frozen", "hsrl.thermal"):
        importlib.import_module(m)
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_queue
    assert callable(run_queue.start_thermal) and callable(run_queue.gate)
