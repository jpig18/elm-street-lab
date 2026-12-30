"""How close do the page's own specks come to OpenFOAM's exhaust? Run after report.py: python src/check_page.py

OpenFOAM solves the exhaust for a few parked engines. The page's code (field.js) runs the same engines, and the two are compared where a person can stand.
Then again with each in-between wind left out and mixed from its neighbours, to see what mixing costs.
"""
import csv, json, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from report import *
from simulate import SOURCES, VANS
ALL = {k: v for k, v in {**SOURCES, **VANS}.items() if k in ("lane", "bus") or k.startswith("van")}
def page(job): k, blend = job; return json.loads(subprocess.run(["node", str(ROOT / "src/check_page.mjs"), str(k), *(["blend"] if blend else [])], capture_output=True, text=True, check=True).stdout)


if __name__ == "__main__":
    want = {k: [s for s in ALL if s in raw(run(k))[1]] for k in range(16) if done(run(k))}; pipes = {s: dict(min=[a[0], a[2], -b[1]], max=[b[0], b[2], -a[1]]) for s, (a, b, *_) in ALL.items()}
    (BUILD / "check.json").write_text(json.dumps(dict(want=want, pipes=pipes, x=C["x"].tolist(), z=C["z"].tolist())))
    jobs = [(k, False) for k in want] + [(k, True) for k in want if k % 2]
    with ThreadPoolExecutor(4) as pool: got = list(pool.map(page, jobs))
    X = np.c_[C["x"], C["z"]] + .5; d = np.linalg.norm(X[:, None] - X[None], axis=-1); W = np.where(d <= 1.5, 1 - d / 2, 0); rows, all_ = [], {False: [], True: []}        # a person's reach, as in field.js
    for (k, blend), result in zip(jobs, got):
        for s in want[k]:
            c = breath(run(k), s); ok = np.isfinite(c); true = (W[:, ok] @ c[ok]) / np.maximum(W[:, ok].sum(1), 1e-9); mine = np.array(result[s]) * UNIT; w = walk & ok; a, b = true[w], mine[w]; low = a.mean() * .2          # below a fifth of the average counts as a fifth: there is next to nothing to breathe
            r = np.maximum(b, low) / np.maximum(a, low); all_[blend].append(r); side = lambda v: v[w & stop].mean() / max(v[w & ~stop].mean(), 1e-9)
            rows.append(dict(wind_from=NICE[k], wind="mixed from neighbours 45 degrees apart" if blend else "simulated", engine=s, sidewalk_openfoam=round(a.mean()), sidewalk_page=round(b.mean()), within_2x_pct=round(100 * float(np.mean((r > .5) & (r < 2)))), rank_match=round(float(np.corrcoef(a.argsort().argsort(), b.argsort().argsort())[0, 1]), 2), stop_over_other_openfoam=round(float(side(true)), 2), stop_over_other_page=round(float(side(mine)), 2)))
    with open(OUT / "page_check.csv", "w", newline="") as h: w = csv.DictWriter(h, rows[0]); w.writeheader(); w.writerows(rows)
    for r in rows: print(" | ".join(str(v) for v in r.values()))
    for b, r in all_.items():
        if r: r = np.concatenate(r); print("mixed" if b else "simulated", "within 2x", round(100 * np.mean((r > .5) & (r < 2))), "median", np.median(r).round(2))
