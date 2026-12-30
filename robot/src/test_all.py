"""Every test drive, as soon as its policy is there. Skips finished ones. Run: python src/test_all.py [processes]"""
import subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import world as W
from train_all import JOBS as TRAINED
OTHER = dict(west="east", east="west"); RUNS = W.ROOT / "build/runs"
PLANNERS = [f"planner-{k}_{h}_0" for k in ("full", "plain") for h in W.HALVES]
MORE = [f"boxes_{h}_{s}@flat" for s in (1, 2, 3) for h in W.HALVES] + [f"boxes_{h}_{s}@{v}" for v in ("no_curbs", "no_objects") for s in (1, 2) for h in W.HALVES] + [f"{m}_{h}_1@{v}" for v in ("bumps", "wet", "rough", "lined_up") for m in ("boxes", "curbs") for h in W.HALVES]
FULL = [f"{m}_{h}_{s}" for m, h, s in TRAINED]; lock = threading.Lock()
JOBS = PLANNERS + FULL[:8] + MORE[:2] + FULL[8:16] + MORE[2:] + FULL[16:]


def ready(j):
    if j.startswith("planner"): return True
    m, h, s = j.split("@")[0].rsplit("_", 2); return (W.ROOT / f"build/policies/{m}_{OTHER[h]}_{s}.npz").exists()


def work(_):
    """Take the first job whose policy is there, until none are left."""
    while True:
        with lock:
            JOBS[:] = [j for j in JOBS if not (RUNS / f"{j}.npz").exists()]; j = next(filter(ready, JOBS), None)
            if j: JOBS.remove(j)
            elif not JOBS: return
        if not j: time.sleep(20); continue
        r = subprocess.run([sys.executable, str(W.ROOT / "src/drive.py"), j], capture_output=True, text=True); print(r.stdout.strip() if r.returncode == 0 else r.stderr[-800:], flush=True)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    with ThreadPoolExecutor(n) as p: list(p.map(work, range(n)))
