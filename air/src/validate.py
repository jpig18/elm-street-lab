"""Check the setup against wind tunnel measurements of a street with trees: CODASC, Karlsruhe Institute of Technology (codasc.de).

One street, buildings as tall as the street is wide (H = 18 m at full size), 10 H long, wind straight across it, exhaust from four lines on the road.
Run: python src/validate.py
"""
import csv, sys, urllib.request
from flow import *
H = 18.; URL = "https://www.umweltaerodynamik.de/bilder-originale/CODA/conzdata_dat/"; DATA = BUILD / "codasc"; DATA.mkdir(parents=True, exist_ok=True)
CASES = {"no trees": ("0,0_000", None), "light trees": ("1,0_080", 80 / 150), "dense trees": ("1,0_200", 200 / 150)}      # pressure loss per metre, model scale 1:150 to full size
def measured(angle, tag, wall):
    f = DATA / f"1_{angle:02d}_{tag}_{wall}.txt"
    if not f.exists(): f.write_bytes(urllib.request.urlopen(URL + f.name).read())
    return np.array([[float(v) for v in l.replace(",", ".").split()] for l in f.read_text().splitlines()[1:] if l.strip()])


def make(fine=1):
    s = {1: 4, 2: 5}[fine]; mesh(f"codasc{fine}", (-200, 330, -260, 260), (-60, 60, -120, 120), 16, (144, 9), inside=(0.3, 0.2, 100),
        boxes=[(s, (-14, -110, 0), (14, 110, 22)), (s - 1, (-45, -110, 0), (55, 110, 30)), (s - 2, (-70, -130, 0), (120, 130, 50))], solids=[("walls", s, (-27, -90, -5), (-9, 90, 18)), ("ring", s, (9, -90, -5), (27, 90, 18))])


def score(name, angle, tag):
    z = np.load(BUILD / f"run/{name}/cells.npz"); c = z["cells"]; U = float(z["U10"]); q = c[:, 8:12].sum(1) * U * H * 55; out = []       # c+ = c U_H H / (Q / l)
    from scipy.interpolate import LinearNDInterpolator
    for wall, x in (("A", -8.25), ("B", 8.25)):                                 # measured 0.75 m (full size) in front of each wall
        m = measured(angle, tag, wall); near = c[abs(c[:, 0] - x) < 2.6]; v = q[abs(c[:, 0] - x) < 2.6]
        y, h = m[:, 0] * H, np.clip(m[:, 1] * H, .55, 17.4); from scipy.spatial import cKDTree; dist, i = cKDTree(near[:, :3]).query(np.c_[np.full(len(y), x), y, h], 4); w = 1 / (dist + .05); out.append(np.c_[m[:, 2], (v[i] * w).sum(1) / w.sum(1), m[:, 1]])
    return out


if __name__ == "__main__":
    lines = {f"l{i}": ((-9 + f * H - .5, -110, 0), (-9 + f * H + .5, 110, 1)) for i, f in enumerate((.23, .35, .65, .77))}; rows = []
    if not (BUILD / "mesh/codasc1/log.check").exists(): make()
    for turb, angles in (("kEpsilon", [int(a) for a in sys.argv[1:]] or (90, 45)),):
        for angle in angles:
            for label, (tag, lam) in CASES.items():
                trees = [((0, 0, 12), (4.5, 90, 6))] if lam else None; name = f"codasc_{turb}_{angle}_{tag}"
                solve(name, "codasc1", 180 if angle == 90 else 225, lines, trees, LAD=(lam or 0) / 2 / .2, box_trees=True, U10=4.65, ref=18, z0=.33, street=.01, turb=turb, end=250, keep=((-30, -100, 0), (30, 100, 25)))
                got = score(name, angle, tag); both = np.concatenate(got)
                for wall, o in (("upwind building", got[0]), ("downwind building", got[1]), ("both", both)):
                    m, q = o[:, 0], o[:, 1]; rows.append(dict(wind_deg=angle, trees=label, wall=wall, tunnel=round(m.mean(), 1), model=round(q.mean(), 1), within_2x_pct=round(100 * float(np.mean((q > m / 2) & (q < m * 2)))), correlation=round(float(np.corrcoef(m, q)[0, 1]), 2)))
    for r in rows:                                                              # what the trees change, in the tunnel and in the model
        base = next(b for b in rows if (b["wind_deg"], b["wall"], b["trees"]) == (r["wind_deg"], r["wall"], "no trees"))
        for k in ("tunnel", "model"): r[f"{k}_change_from_trees_pct"] = round(100 * (r[k] / base[k] - 1))
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results/validation.csv", "w", newline="") as h: w = csv.DictWriter(h, rows[0]); w.writeheader(); w.writerows(rows)
    for r in rows: print(" | ".join(str(v) for v in r.values()))
