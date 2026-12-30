"""Tables and the files behind the page. Run after simulate.py: python src/report.py

The question, fixed before the eight in-between winds were run: at nose height, does the sidewalk the wind comes from (upwind) get more
of the traffic's exhaust than the one it blows towards (downwind), and by how much?
"""
import csv, json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).parents[1]; sys.path.insert(0, str(ROOT.parent / "common")); BUILD, OUT = ROOT / "build", ROOT / "results"; OUT.mkdir(exist_ok=True)
from street import cells
WIND = json.loads((ROOT / "data/wind.json").read_text()); SECT = WIND["sectors"]; C = cells(); n = len(C["x"]); walk = C["sidewalk"]; stop = C["z"] < 0      # stop: the bus stop side
NICE = ["north-northwest", "north", "north-northeast", "northeast", "east-northeast", "east", "east-southeast", "southeast", "south-southeast", "south", "south-southwest", "southwest", "west-southwest", "west", "west-northwest", "northwest"]
UNIT = 1e6                                                                       # micrograms of exhaust in a cubic metre, for each gram a second that comes out, in a wind of 1 m/s
cache = {}


def raw(name):
    if name not in cache:
        z = np.load(BUILD / f"run/{name}/cells.npz"); cache.clear(); cache[name] = (z["cells"], list(z["names"]), float(z["U10"]))
    return cache[name]


def done(name): return (BUILD / f"run/{name}/done.json").exists()
def run(k): return f"wind_{k:02d}"


def breath(name, source):
    """Exhaust at 1 to 2 m above the ground, averaged over every square metre a person could stand on, for a wind of 1 m/s at 10 m."""
    q, names, U = raw(name); m = (q[:, 2] > 1) & (q[:, 2] < 2); q = q[m]; look = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(C["x"], C["z"]))}
    i = np.array([look.get((a, b), -1) for a, b in zip(np.floor(q[:, 0]).astype(int), np.floor(-q[:, 1]).astype(int))]); k = i >= 0; v = q[k, 3]; i = i[k]; air = np.bincount(i, v, n)
    c = np.bincount(i, v * q[k, 8 + names.index(source)], n) / np.maximum(air, 1e-9); c = np.maximum(c, 0); c[air < .25] = np.nan; return c * U * UNIT                    # a square that is mostly inside something has no answer


def sides(c): m = lambda w: float(np.nanmean(c[walk & w])); return m(stop), m(~stop)
def across(k): return float(np.sin(np.radians(SECT[k]["local_angle"])))           # 1: straight from the stop side. -1: straight from the other side. 0: along the street


def row(what, k, name, source):
    a, b = sides(breath(name, source)); s = across(k); up, down = (a, b) if s > 0 else (b, a)
    return dict(case=what, source=source, wind_from=NICE[k], compass=SECT[k]["wind_from_compass"], share_of_year=SECT[k]["share"], angle_to_street_deg=round(abs(np.degrees(np.arcsin(s))), 1), stop_side=round(a), other_side=round(b),
        upwind_side="none" if abs(s) < .01 else "stop" if s > 0 else "other", upwind_over_downwind="" if abs(s) < .01 else round(up / down, 2))


def field():
    """What the page loads. wind.bin: wind and mixing on a coarse grid, for each direction, per 1 m/s of wind at 10 m, as signed square roots. -128 in the last byte is solid."""
    G = dict(x0=-96, dx=1.25, nx=119, y0=-11.2, dy=.7, ny=33, z=[.25, .75, 1.3, 2, 3, 4.2, 5.6, 7.5, 10, 13, 16]); X = np.stack(np.meshgrid(G["z"], G["y0"] + np.arange(G["ny"]) * G["dy"], G["x0"] + np.arange(G["nx"]) * G["dx"], indexing="ij")[::-1], -1).reshape(-1, 3)
    solid = np.load(BUILD / "solid.npz")["street"]; ij = np.minimum(np.floor((X - [-108, -58, -1]) / .25).astype(int), [9999, 9999, 63]); inside = solid[tuple(ij.T)]
    from scene import BUS; inside |= np.all([(X[:, i] > BUS[a][0]) & (X[:, i] < BUS[a][1]) for i, a in enumerate("xyz")], 0)
    ks = [k for k in range(16) if done(run(k))]; out = np.zeros((16, len(X), 4), "f4")
    for k in ks:
        q, _, U = raw(run(k)); d, i = cKDTree(q[:, :3]).query(X, 6); w = 1 / (d + .1) ** 2; w /= w.sum(1, keepdims=True); out[k, :, :3] = (q[i, 4:7] * w[..., None]).sum(1) / U; out[k, :, 3] = (q[i, 7] * w).sum(1) / U / .5
    top, dtop = float(abs(out[..., :3]).max()), float(out[..., 3].max()); enc = lambda v, t: np.round(np.sign(v) * np.sqrt(np.minimum(abs(v) / t, 1)) * 127).astype("i1")
    b = np.concatenate([enc(out[..., :3], top), enc(out[..., 3:], dtop)], -1); b[:, inside] = (0, 0, 0, -128); (OUT / "wind.bin").write_bytes(b.tobytes()); return {**G, "max": top, "dmax": dtop}, ks


if __name__ == "__main__":
    rows = [row("main", k, run(k), s) for s in ("lane", "bus") for k in range(16) if done(run(k))]
    for s in ("roof", "lane_sct03", "lane_sct09"): rows += [row({"roof": "bus with its pipe on the roof", "lane_sct03": "faster mixing", "lane_sct09": "slower mixing"}[s], k, run(k), s) for k in range(16) if done(run(k))]
    for name, k, what in (("wind_14_coarse", 14, "coarse mesh"), ("wind_14_fine", 14, "fine mesh"), ("wind_06_fine", 6, "fine mesh")):
        if done(name): rows += [row(what, k, name, s) for s in ("lane", "bus")]
    with open(OUT / "sides.csv", "w", newline="") as h: w = csv.DictWriter(h, rows[0]); w.writeheader(); w.writerows(rows)
    for r in rows: print(" | ".join(str(v) for v in r.values()))
    grid, ks = field(); L = [r for r in rows if r["case"] == "main" and r["source"] == "lane"]
    page = dict(grid=grid, winds=ks, sectors=[dict(name=NICE[s["k"]], compass=s["wind_from_compass"], share=s["share"], ms=s["mean_ms"]) for s in SECT], calm=WIND["calm"], walk=[[int(a), int(b)] for a, b, w in zip(C["x"], C["z"], walk) if w])
    (OUT / "page.json").write_text(json.dumps(page, separators=(",", ":")))
