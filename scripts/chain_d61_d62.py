"""Run D61 (paper-like VoteMatch queue), then D62 (robustness inference + readings), one after the other, never in
parallel.
D62 starts only if all 5 D61 runs finished (metrics.json); if the queue was paused (results/STOP) or a run failed twice,
the chain stops and D62 is left for later. Log: results/logs/chain_d61_d62.log.
Usage: python -I scripts/chain_d61_d62.py
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
LOG = ROOT / "results" / "logs" / "chain_d61_d62.log"


def say(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}\n")


def step(args, name):
    say(f"start {name}: {' '.join(args)}")
    with open(ROOT / "results" / "logs" / f"chain_{name}.log", "a", encoding="utf-8") as out:
        rc = subprocess.run([PY, "-I", *args], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT).returncode
    say(f"end {name}: rc={rc}")
    return rc


def main():
    step(["scripts/run_queue.py", "--only", "votematch_rs"], "d61_queue")
    done = [(ROOT / "results" / "votematch" / f"f{k}s{k}_vm_soft_rs" / "metrics.json").exists() for k in range(5)]
    if not all(done):
        say(f"D61 incomplete ({sum(done)}/5 runs finished): D62 NOT started. Resume with "
            "scripts/resume_votematch_rs.bat, then run D62 by hand.")
        return
    time.sleep(30)                      # let the GPU settle and the queue release its lock
    if step(["analysis/robustness_check.py", "--infer"], "d62_infer") == 0:
        step(["analysis/robustness_check.py"], "d62_readings")
    say("chain finished")


if __name__ == "__main__":
    main()
