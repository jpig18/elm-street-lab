"""Train every policy: more of the robots that matter most, because learning is random. Skips finished ones.
Run: python src/train_all.py [processes]. About 20 minutes each on one free core, 28 in all."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import world as W
ORDER = [(m, 1) for m in ("boxes", "street", "boxes+curbs", "curbs")] + [("boxes", 2), ("curbs", 2), ("boxes+curbs", 2), ("street", 2), ("boxes", 3), ("curbs", 3), ("objects", 1), ("boxes+curbs", 3), ("boxes", 4), ("curbs", 4)]
JOBS = [(m, h, s) for m, s in ORDER for h in W.HALVES]
def run(j):
    if (W.ROOT / f"build/policies/{j[0]}_{j[1]}_{j[2]}.npz").exists(): return
    r = subprocess.run([sys.executable, str(W.ROOT / "src/train.py"), *map(str, j)], capture_output=True, text=True); print(r.stdout.strip().splitlines()[-1] if r.returncode == 0 else r.stderr[-800:], flush=True)
if __name__ == "__main__":
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p: list(p.map(run, JOBS))
