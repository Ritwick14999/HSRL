"""Thermal-aware execution: temperature monitoring, logging, pacing and cooldown that never change results.

What it does
  - A background thread samples the GPU (NVML via nvidia-ml-py; fallback: nvidia-smi) and the CPU (Windows thermal
    zone through the PDH performance-counter API; fallback: none) and keeps the latest readings.
  - ThermalGuard.step(stage) is called once per training step or inference batch. It only reads cached values and,
    when the device is hot, sleeps:
        below hard_c              nothing (the default: target_c = hard_c, so there is no gradual slowdown)
        target_c .. hard_c        optional: a pause proportional to the excess, up to `max_pause` x the step time
        hard_c or above           cooldown: wait until every monitored device is at or below resume_c, then go on
        emergency_c or above      the same cooldown, and results/STOP is created so the queue stops after this run
    Defaults (2026-11-11): GPU pause at 80 C, resume at 75 C; CPU pause at 85 C, resume at 80 C.
  - Everything is logged to <run_dir>/thermal_log.csv and summarised in metrics.json ("thermal").

What it never does
  Batch sizes, worker counts, precision, learning rates, epochs, random streams and the order of computations are
  untouched. Sleeping between steps cannot change any number: every random stream in this project is seeded per
  loader/stream, not by time, and data-loader workers prefetch the same batches whatever the timing. Verified by
  byte-identical reruns (ASSUMPTIONS.md, thermal entry).

Configuration: configs/thermal.yaml (all keys optional; a run config may override them in a `thermal:` block).
Missing sensors are reported once and that device is simply not used for decisions.
"""
import csv
import ctypes
import os
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DEFAULTS = {
    "enabled": True,
    "gpu": {"target_c": 80.0, "hard_c": 80.0, "resume_c": 75.0, "emergency_c": 85.0},   # pause only
    "cpu": {"target_c": 85.0, "hard_c": 85.0, "resume_c": 80.0, "emergency_c": 95.0, "smooth_samples": 3},  # at the limit
    "poll": {"gpu_s": 2.0, "cpu_s": 5.0},
    "pacing": {"max_pause": 0.0},             # optional gradual pacing (off): excess (0..1) x max_pause x step time
    "cooldown": {"check_s": 2.0, "max_wait_s": 1800.0, "empty_cache": True},
    "emergency_stop_queue": True,
    "start_gate": {"gpu_c": 75.0, "cpu_c": 80.0, "max_wait_s": 1800.0},
    "backstop": {"enabled": True, "sustain_s": 30.0},
    "gpu_power_limit_w": None,                # optional; applied only if the driver allows it (not this laptop)
    "log_interval_s": 2.0,
    "debug_force_cooldown_steps": [],         # test only: forced cooldowns at these step counts (proves neutrality)
    "debug_force_cooldown_s": 3.0,
}


def merge(base, upd):
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in (upd or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_thermal_config(run_cfg=None, path=ROOT / "configs" / "thermal.yaml"):
    import yaml
    cfg = merge(DEFAULTS, yaml.safe_load(open(path)) if Path(path).exists() else {})
    return merge(cfg, (run_cfg or {}).get("thermal"))


# ------------------------------------------------------------------------------------------- sensors
class GpuSensor:
    """NVML first (microseconds per read), nvidia-smi as fallback, else unavailable."""

    FIELDS = ("gpu_temp_c", "gpu_util_pct", "gpu_mem_used_mb", "gpu_mem_total_mb", "gpu_power_w", "gpu_sm_mhz",
              "gpu_clock_reasons")

    def __init__(self, index=0):
        self.index, self.kind, self.note = index, None, ""
        try:
            import pynvml
            pynvml.nvmlInit()
            self.nv, self.h, self.kind = pynvml, pynvml.nvmlDeviceGetHandleByIndex(index), "nvml"
            try:      # plausibility bound for power readings (NVML returns nonsense in deep idle states)
                self.max_w = pynvml.nvmlDeviceGetEnforcedPowerLimit(self.h) / 1000.0
            except Exception:
                self.max_w = 250.0
            return
        except Exception as e:
            self.note = f"NVML unavailable ({type(e).__name__}: {e})"
        try:
            subprocess.run(["nvidia-smi", "-L"], capture_output=True, timeout=10, check=True)
            self.kind = "nvidia-smi"
        except Exception as e:
            self.note += f"; nvidia-smi unavailable ({type(e).__name__})"

    def _power(self, w):
        """None for impossible readings (above 1.2 x the enforced board limit), seen in deep idle states."""
        return w if 0.0 <= w <= 1.2 * getattr(self, "max_w", 250.0) else None

    def read(self):
        if self.kind == "nvml":
            nv, h = self.nv, self.h
            out = {"gpu_temp_c": float(nv.nvmlDeviceGetTemperature(h, nv.NVML_TEMPERATURE_GPU))}
            for key, fn in (("gpu_util_pct", lambda: nv.nvmlDeviceGetUtilizationRates(h).gpu),
                            ("gpu_mem_used_mb", lambda: nv.nvmlDeviceGetMemoryInfo(h).used / 2 ** 20),
                            ("gpu_mem_total_mb", lambda: nv.nvmlDeviceGetMemoryInfo(h).total / 2 ** 20),
                            ("gpu_power_w", lambda: self._power(nv.nvmlDeviceGetPowerUsage(h) / 1000.0)),
                            ("gpu_sm_mhz", lambda: nv.nvmlDeviceGetClockInfo(h, nv.NVML_CLOCK_SM)),
                            ("gpu_clock_reasons", lambda: hex(nv.nvmlDeviceGetCurrentClocksEventReasons(h)))):
                try:
                    out[key] = fn()
                except Exception:
                    out[key] = None
            return out
        if self.kind == "nvidia-smi":
            q = "temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,clocks.sm,clocks_event_reasons.active"
            r = subprocess.run(["nvidia-smi", f"--id={self.index}", f"--query-gpu={q}", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=10)
            vals = [v.strip() for v in r.stdout.strip().split(",")]
            num = lambda v: float(v) if v.replace(".", "", 1).isdigit() else None
            return {"gpu_temp_c": num(vals[0]), "gpu_util_pct": num(vals[1]), "gpu_mem_used_mb": num(vals[2]),
                    "gpu_mem_total_mb": num(vals[3]), "gpu_power_w": num(vals[4]), "gpu_sm_mhz": num(vals[5]),
                    "gpu_clock_reasons": vals[6] if len(vals) > 6 else None}
        return {}

    def power_limit(self, watts):
        """Set the board power limit if the driver allows it, clamped to the driver's own [min, max]. Returns a status
        string and the previous limit (mW) for restore. Needs administrator rights; most laptop GPUs refuse."""
        if self.kind != "nvml":
            return "unsupported (no NVML)", None
        nv, h = self.nv, self.h
        try:
            lo, hi = nv.nvmlDeviceGetPowerManagementLimitConstraints(h)
            old = nv.nvmlDeviceGetPowerManagementLimit(h)
            mw = int(min(max(watts * 1000, lo), hi, old))       # never above the current or the hardware maximum
            nv.nvmlDeviceSetPowerManagementLimit(h, mw)
            return f"set to {mw / 1000:.0f} W (allowed {lo / 1000:.0f}-{hi / 1000:.0f} W)", old
        except Exception as e:
            return f"unsupported ({type(e).__name__}: {e})", None

    def restore_power_limit(self, old_mw):
        if old_mw is not None and self.kind == "nvml":
            try:
                self.nv.nvmlDeviceSetPowerManagementLimit(self.h, old_mw)
            except Exception:
                pass


class _PdhValue(ctypes.Structure):
    _fields_ = [("CStatus", ctypes.c_ulong), ("doubleValue", ctypes.c_double)]


class _PdhItem(ctypes.Structure):
    _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", _PdhValue)]


class CpuSensor:
    """Windows "Thermal Zone Information" performance counter (no admin rights needed; the hottest zone is used),
    read through pdh.dll in milliseconds. CPU load from psutil when installed. Elsewhere: unavailable."""

    PATH = r"\Thermal Zone Information(*)\High Precision Temperature"     # tenths of a kelvin

    def __init__(self):
        self.kind, self.note, self.psutil = None, "", None
        try:
            import psutil
            self.psutil = psutil
            psutil.cpu_percent(None)
        except Exception:
            pass
        if os.name != "nt":
            self.note = "CPU temperature: only the Windows thermal-zone counter is implemented"
            return
        try:
            self.pdh = ctypes.WinDLL("pdh.dll")
            self.q, self.c = ctypes.c_void_p(), ctypes.c_void_p()
            if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.q)) != 0:
                raise OSError("PdhOpenQueryW failed")
            if self.pdh.PdhAddEnglishCounterW(self.q, self.PATH, None, ctypes.byref(self.c)) != 0:
                raise OSError("thermal-zone counter not available")
            self.pdh.PdhCollectQueryData(self.q)
            if self._temp() is None:
                raise OSError("thermal-zone counter returned no value")
            self.kind = "pdh-thermal-zone"
        except Exception as e:
            self.note = f"CPU temperature unavailable ({e})"

    def _temp(self):
        if self.pdh.PdhCollectQueryData(self.q) != 0:
            return None
        size, count = ctypes.c_ulong(0), ctypes.c_ulong(0)
        self.pdh.PdhGetFormattedCounterArrayW(self.c, 0x200, ctypes.byref(size), ctypes.byref(count), None)
        if size.value == 0:
            return None
        buf = ctypes.create_string_buffer(size.value)
        if self.pdh.PdhGetFormattedCounterArrayW(self.c, 0x200, ctypes.byref(size), ctypes.byref(count), buf) != 0:
            return None
        items = ctypes.cast(buf, ctypes.POINTER(_PdhItem))
        temps = [items[i].FmtValue.doubleValue / 10.0 - 273.15 for i in range(count.value) if items[i].FmtValue.CStatus == 0]
        temps = [t for t in temps if -20.0 < t < 130.0]
        return max(temps) if temps else None

    def read(self):
        out = {"cpu_load_pct": self.psutil.cpu_percent(None) if self.psutil else None}
        if self.kind:
            out["cpu_temp_c"] = self._temp()
        return out


# ------------------------------------------------------------------------------------------- monitor + guard
class ThermalMonitor:
    """Background sampler: latest readings, a short CPU history for smoothing, and an optional CSV log."""

    LOG_FIELDS = ["time", "elapsed_s", "stage", "step", "state", "action", "pause_s", *GpuSensor.FIELDS,
                  "torch_alloc_mb", "torch_reserved_mb", "cpu_temp_c", "cpu_temp_smooth_c", "cpu_load_pct"]

    def __init__(self, cfg, log_path=None, gpu=None, cpu=None):
        self.cfg, self.t0, self.lock = cfg, time.time(), threading.Lock()
        self.gpu = gpu if gpu is not None else GpuSensor()
        self.cpu = cpu if cpu is not None else CpuSensor()
        self.latest, self.cpu_hist = {}, []
        self.stage, self.step, self.state, self.action, self.pause_s = "", 0, "ok", "", 0.0
        self.log_path, self._log, self._f = log_path, None, None
        self._stop = threading.Event()
        self._last = {"gpu": 0.0, "cpu": 0.0, "log": 0.0}
        self.sample(force=True)
        self.thread = threading.Thread(target=self._loop, daemon=True, name="thermal-monitor")
        self.thread.start()

    def sample(self, force=False):
        now = time.time()
        new = {}
        if force or now - self._last["gpu"] >= self.cfg["poll"]["gpu_s"]:
            try:
                new.update(self.gpu.read())
            except Exception:
                pass
            self._last["gpu"] = now
        if force or now - self._last["cpu"] >= self.cfg["poll"]["cpu_s"]:
            try:
                c = self.cpu.read()
            except Exception:
                c = {}
            new.update(c)
            if c.get("cpu_temp_c") is not None:
                self.cpu_hist = (self.cpu_hist + [c["cpu_temp_c"]])[-int(self.cfg["cpu"]["smooth_samples"]):]
            self._last["cpu"] = now
        try:
            import torch
            if torch.cuda.is_available() and torch.cuda.is_initialized():
                new["torch_alloc_mb"] = torch.cuda.memory_allocated() / 2 ** 20
                new["torch_reserved_mb"] = torch.cuda.memory_reserved() / 2 ** 20
        except Exception:
            pass
        with self.lock:
            self.latest.update(new)
            if self.cpu_hist:
                h = sorted(self.cpu_hist)
                self.latest["cpu_temp_smooth_c"] = h[len(h) // 2]
        if self.log_path and (force or now - self._last["log"] >= self.cfg["log_interval_s"]):
            self.write_log()
            self._last["log"] = now

    def write_log(self, action=None):
        if not self.log_path:
            return
        if self._f is None:
            new = not Path(self.log_path).exists()
            self._f = open(self.log_path, "a", newline="")
            self._log = csv.DictWriter(self._f, self.LOG_FIELDS, extrasaction="ignore")
            if new:
                self._log.writeheader()
        with self.lock:
            row = dict(self.latest)
        fmt = lambda v: round(v, 2) if isinstance(v, float) else v
        self._log.writerow({**{k: fmt(v) for k, v in row.items()}, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "elapsed_s": round(time.time() - self.t0, 1), "stage": self.stage, "step": self.step,
                            "state": self.state, "action": action if action is not None else self.action,
                            "pause_s": round(self.pause_s, 3)})
        self._f.flush()

    def _loop(self):
        while not self._stop.wait(0.5):
            self.sample()

    def temps(self):
        with self.lock:
            return self.latest.get("gpu_temp_c"), self.latest.get("cpu_temp_smooth_c")

    def close(self):
        self._stop.set()
        self.thread.join(timeout=5)
        if self._f:
            self._f.close()


class ThermalGuard:
    """Called once per step / batch from the main thread. Decisions use cached readings only; actions are sleeps."""

    def __init__(self, cfg, log_path=None, stop_file=ROOT / "results" / "STOP", monitor=None, sleep=time.sleep,
                 clock=time.time):
        self.cfg, self.stop_file, self.sleep, self.clock = cfg, Path(stop_file), sleep, clock
        self.mon = monitor if monitor is not None else ThermalMonitor(cfg, log_path)
        self.steps, self.t_last, self.step_ema = 0, None, None
        self.stats = {"paced_s": 0.0, "cooldown_s": 0.0, "n_cooldowns": 0, "n_paced_steps": 0, "max_gpu_c": None,
                      "max_cpu_c": None, "emergency": False, "power_limit": "not requested", "events": []}
        self._old_power = None
        if cfg.get("gpu_power_limit_w"):
            self.stats["power_limit"], self._old_power = self.mon.gpu.power_limit(float(cfg["gpu_power_limit_w"]))
        self.sensors = {"gpu": self.mon.gpu.kind or f"unavailable: {self.mon.gpu.note}",
                        "cpu": self.mon.cpu.kind or f"unavailable: {self.mon.cpu.note}"}
        print(f"[thermal] sensors: GPU {self.sensors['gpu']}; CPU {self.sensors['cpu']}. Targets: GPU "
              f"{cfg['gpu']['target_c']:.0f}/{cfg['gpu']['hard_c']:.0f} C, CPU {cfg['cpu']['target_c']:.0f}/"
              f"{cfg['cpu']['hard_c']:.0f} C, resume at {cfg['gpu']['resume_c']:.0f}/{cfg['cpu']['resume_c']:.0f} C; "
              f"power limit: {self.stats['power_limit']}", flush=True)

    # ---- decisions
    def _excess(self, g, c):
        """0 below target, 1 at the hard threshold (both devices; the larger counts)."""
        ex = 0.0
        for t, d in ((g, self.cfg["gpu"]), (c, self.cfg["cpu"])):
            if t is not None:
                ex = max(ex, (t - d["target_c"]) / max(1e-6, d["hard_c"] - d["target_c"]))
        return max(0.0, ex)

    def _over(self, g, c, key):
        return (g is not None and g >= self.cfg["gpu"][key]) or (c is not None and c >= self.cfg["cpu"][key])

    def _safe(self, g, c):
        return (g is None or g <= self.cfg["gpu"]["resume_c"]) and (c is None or c <= self.cfg["cpu"]["resume_c"])

    def _track(self, g, c):
        for k, t in (("max_gpu_c", g), ("max_cpu_c", c)):
            if t is not None and (self.stats[k] is None or t > self.stats[k]):
                self.stats[k] = round(float(t), 1)

    def step(self, stage=""):
        now = time.perf_counter()
        if self.t_last is not None:
            dt = now - self.t_last
            self.step_ema = dt if self.step_ema is None else 0.9 * self.step_ema + 0.1 * dt
        self.steps += 1
        self.mon.stage, self.mon.step = stage, self.steps
        g, c = self.mon.temps()
        self._track(g, c)
        if self.steps in set(self.cfg.get("debug_force_cooldown_steps") or []):
            self._cooldown(stage, g, c, forced=True)
        elif self._over(g, c, "emergency_c"):
            self._emergency(stage, g, c)
        elif self._over(g, c, "hard_c"):
            self._cooldown(stage, g, c)
        else:
            ex = self._excess(g, c)
            if ex > 0 and self.step_ema:
                p = min(1.0, ex) * self.cfg["pacing"]["max_pause"] * self.step_ema
                if p > 0:
                    self.mon.state, self.mon.pause_s = "pacing", p
                    self.stats["paced_s"] += p
                    self.stats["n_paced_steps"] += 1
                    self.sleep(p)
                else:
                    self.mon.state, self.mon.pause_s = "ok", 0.0
            else:
                self.mon.state, self.mon.pause_s = "ok", 0.0
        self.t_last = time.perf_counter()

    def _emergency(self, stage, g, c):
        self.stats["emergency"] = True
        if self.cfg.get("emergency_stop_queue") and not self.stop_file.exists():
            try:
                self.stop_file.parent.mkdir(parents=True, exist_ok=True)
                self.stop_file.touch()
            except Exception:
                pass
        print(f"[thermal] EMERGENCY at {stage}: GPU {g} C, CPU {c} C. Pausing; the queue stops after this run.", flush=True)
        self._cooldown(stage, g, c, label="emergency")

    def _cooldown(self, stage, g, c, forced=False, label="cooldown"):
        t0 = self.clock()
        self.stats["n_cooldowns"] += 1
        self.mon.state, self.mon.action = label, f"{label} start"
        self.mon.write_log(f"{label} start (GPU {g}, CPU {c})")
        print(f"[thermal] {label} at {stage} step {self.steps}: GPU {g} C, CPU {c} C; waiting for <= "
              f"{self.cfg['gpu']['resume_c']:.0f}/{self.cfg['cpu']['resume_c']:.0f} C", flush=True)
        if self.cfg["cooldown"].get("empty_cache"):
            try:
                import torch
                if torch.cuda.is_available() and torch.cuda.is_initialized():
                    torch.cuda.empty_cache()          # allocator cache only; no tensor or result is touched
            except Exception:
                pass
        while True:
            self.sleep(self.cfg["cooldown"]["check_s"])
            g, c = self.mon.temps()
            waited = self.clock() - t0
            if forced and waited >= self.cfg.get("debug_force_cooldown_s", 3.0):
                break
            if not forced and self._safe(g, c):
                break
            if waited >= self.cfg["cooldown"]["max_wait_s"]:
                print(f"[thermal] cooldown limit {self.cfg['cooldown']['max_wait_s']:.0f} s reached (GPU {g}, CPU {c}); "
                      "continuing with pacing", flush=True)
                break
        waited = self.clock() - t0
        self.stats["cooldown_s"] += waited
        self.stats["events"].append({"stage": stage, "step": self.steps, "kind": label + (" (forced test)" if forced else ""),
                                     "seconds": round(waited, 1)})
        self.mon.state, self.mon.action = "ok", ""
        self.mon.write_log(f"{label} end after {waited:.0f} s (GPU {g}, CPU {c})")
        print(f"[thermal] resumed after {waited:.0f} s (GPU {g} C, CPU {c} C)", flush=True)

    def summary(self):
        s = dict(self.stats)
        s.update({k: round(v, 1) for k, v in s.items() if k in ("paced_s", "cooldown_s")})
        s["events"] = s["events"][:50]
        return {"sensors": self.sensors, "steps": self.steps, **s,
                "thresholds": {"gpu": self.cfg["gpu"], "cpu": self.cfg["cpu"]}}

    def close(self):
        self.mon.gpu.restore_power_limit(self._old_power)
        self.mon.close()


class NullGuard:
    """thermal.enabled = false: every call is a no-op."""
    stats, sensors = {}, {"gpu": "disabled", "cpu": "disabled"}

    def step(self, stage=""):
        pass

    def summary(self):
        return {"enabled": False}

    def close(self):
        pass


def make_guard(run_cfg=None, log_path=None):
    cfg = load_thermal_config(run_cfg)
    if not cfg.get("enabled", True):
        return NullGuard()
    try:
        return ThermalGuard(cfg, log_path)
    except Exception as e:              # never let monitoring break a run
        print(f"[thermal] disabled: could not start ({type(e).__name__}: {e})", flush=True)
        return NullGuard()


def wait_until_cool(cfg, monitor, log=print):
    """Queue start gate: wait until GPU <= start_gate.gpu_c and CPU <= start_gate.cpu_c (or max_wait_s)."""
    gate, t0 = cfg["start_gate"], time.time()
    while True:
        monitor.sample(force=True)
        g, c = monitor.temps()
        if (g is None or g <= gate["gpu_c"]) and (c is None or c <= gate["cpu_c"]):
            return time.time() - t0
        if time.time() - t0 >= gate["max_wait_s"]:
            log(f"[thermal] start gate: still GPU {g} C, CPU {c} C after {gate['max_wait_s']:.0f} s; starting anyway")
            return time.time() - t0
        if time.time() - t0 < 1.0:
            log(f"[thermal] start gate: GPU {g} C, CPU {c} C; waiting for <= {gate['gpu_c']:.0f}/{gate['cpu_c']:.0f} C")
        time.sleep(cfg["cooldown"]["check_s"])
