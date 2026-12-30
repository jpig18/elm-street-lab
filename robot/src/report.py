"""Tables and the chart, from build/runs. Run: python src/report.py"""
import csv, json, sys
import numpy as np
import world as W, drive as V
RUNS, OUT, N = W.ROOT / "build/runs", W.ROOT / "results", len(W.deliveries("west"))
Q = W.deliveries("west") + W.deliveries("east"); LONG = np.array([q["length"] for q in Q]); ACROSS = np.array([q["across"] for q in Q]); H, OBJ, WALL = W.real(); D_OBJ, D_WALL = W.distance(OBJ), W.distance(WALL)
NAMES = {"boxes": "flat ground, random boxes", "street": "real street in 3D", "boxes+curbs": "random boxes, made-up curbs and ramps", "objects": "real objects, flat ground", "curbs": "real curbs, random boxes", "planner-full": "not learned: planner with the 3D street as its map", "planner-plain": "not learned: planner with building outlines as its map"}


def load(mode, seed, variant=""):
    """Both halves of one robot's test: how each delivery ended, where, and the paths."""
    end, last, road, drop, paths = [], [], [], [], []
    for h in W.HALVES:
        f = np.load(RUNS / f"{mode}_{h}_{seed}{variant}.npz"); e = np.r_[0, np.cumsum(f["n"])]
        for i, a in enumerate(f["end"]): p = f["path"][e[i]:e[i + 1]]; g = H[W.row(p[:, 1]), W.col(p[:, 0])]; end.append(str(a)); last.append(p[-1, :2]); paths.append(p); road.append((g < -.035).mean() * len(p) * .2); drop.append(int((np.diff(g) < -.08).sum()))
    return dict(end=np.array(end), last=np.array(last), road=np.array(road), drop=np.array(drop), paths=paths)
def seeds(mode, variant=""): return [s for s in range(0, 9) if all((RUNS / f"{mode}_{h}_{s}{variant}.npz").exists() for h in W.HALVES)]
def pct(v): return round(100 * float(np.mean(v)), 1)
def what(p):
    """What a robot that hit something was next to."""
    j, i = W.row(p[1]), W.col(p[0]); return "wall" if D_WALL[j, i] < D_OBJ[j, i] else "object"


if __name__ == "__main__":
    rows, got = [], {}
    for mode in NAMES:
        R = [load(mode, s) for s in seeds(mode)]
        if not R: continue
        A = np.array([r["end"] == "arrived" for r in R]); got[mode] = A; each = 100 * A.mean(1); same = lambda e: pct([r["end"] == e for r in R]); hit = [what(r["last"][i]) for r in R for i in np.flatnonzero(r["end"] == "hit")]
        rows.append(dict(learned_in=mode, what=NAMES[mode], robots=len(R), arrived_per_100=round(each.mean(), 1), worst_robot=round(each.min(), 1), best_robot=round(each.max(), 1), spread_sd=round(each.std(ddof=1), 1) if len(R) > 1 else "", same_side=pct(A[:, ~ACROSS]), across_the_road=pct(A[:, ACROSS]), hit=same("hit"), hit_a_wall=round(100 * hit.count("wall") / A.size, 1), stuck=same("stuck"), tipped=same("tipped"), late=same("late"),
            west=pct(A[:, :N]), east=pct(A[:, N:]), seconds_in_road=round(float(np.mean([r["road"] for r in R])), 1), dropped_off_a_curb_pct=pct([r["drop"] > 0 for r in R])))
        print({k: v for k, v in rows[-1].items() if k != "what"})
    with open(OUT / "comparisons.csv", "w", newline="") as f: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    rng = np.random.default_rng(0)
    def gap(a, b, n=4000):
        """Difference in arrivals per 100, with the range you'd expect from other seeds and other deliveries."""
        A, B = got[a], got[b]; d = []
        for _ in range(n): k = rng.integers(2 * N, size=2 * N); d.append(100 * (B[rng.integers(len(B), size=len(B))][:, k].mean() - A[rng.integers(len(A), size=len(A))][:, k].mean()))
        return dict(a=a, b=b, gap=round(100 * float(B.mean() - A.mean()), 1), low=round(float(np.percentile(d, 2.5)), 1), high=round(float(np.percentile(d, 97.5)), 1))
    gaps = [gap(a, b) for a, b in (("boxes", "curbs"), ("boxes", "boxes+curbs"), ("boxes+curbs", "curbs"), ("boxes", "street"), ("boxes", "objects"), ("street", "curbs"), ("planner-plain", "planner-full")) if a in got and b in got]; [print(g) for g in gaps]
    with open(OUT / "gaps.csv", "w", newline="") as f: w = csv.DictWriter(f, gaps[0].keys()); w.writeheader(); w.writerows(gaps)
    var = []                                                           # other tests, next to the standard test of the same robots on the same deliveries
    for v in V.VARIANTS:
        for m in ("boxes", "curbs"):
            S = seeds(m, "@" + v)
            if not S: continue
            E = np.array([load(m, k, "@" + v)["end"] for k in S]); n = E.shape[1] // 2; O = np.array([load(m, k)["end"][np.r_[0:n, N:N + n]] for k in S]); var.append(dict(test=v, learned_in=m, robots=len(S), deliveries=2 * n, arrived_per_100=pct(E == "arrived"), standard_test=pct(O == "arrived"), hit=pct(E == "hit"), stuck=pct(E == "stuck"), tipped=pct(E == "tipped"), late=pct(E == "late"))); print(var[-1])
    with open(OUT / "variants.csv", "w", newline="") as f: w = csv.DictWriter(f, var[0].keys()); w.writeheader(); w.writerows(var)
