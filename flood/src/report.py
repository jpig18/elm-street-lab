"""The numbers, the chart and the files behind the web page, from build/runs. Run: python src/report.py"""
import csv, gzip, json
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
from curbs import road
from ground import AX, BUILD, CELL, HALF, OUT, ROOT, S, xy
from simulate import RUNS, storm

WET = .05                    # flooded means 5 cm of water at the worst moment. Chosen before the first run
G = np.load(BUILD / "ground.npz"); score, walls = G["score"], G["inside"]; walk = ~road() & score; street = road() & score; front = score & (distance_transform_edt(~walls) * CELL < 1.5)
X, Y = np.meshgrid(AX, AX); near = np.hypot(X, Y) < 58; pts = np.stack([X[near], Y[near]], 1); M2 = CELL ** 2
def load(name): return np.load(BUILD / "runs" / f"{name}.npz") if (f := BUILD / "runs" / f"{name}.npz").exists() and f.stat().st_size else None
_tree = {}
def onto(run, v):
    """Triangle values onto the 0.2 m grid, by the triangle a square's middle is nearest to."""
    k = len(run["xy"])
    if k not in _tree: _tree[k] = cKDTree(run["xy"]).query(pts, workers=2)[1]
    out = np.zeros(X.shape, "f4"); out[near] = v[_tree[k]]; out[walls] = 0; return out
TOP = {k: onto(r, r["top"]) for k in RUNS if (r := load(k)) is not None}


def compare(a, b, wet=WET, where=score):
    """a is the plain map, b the street scan."""
    A, B = TOP[a][where] > wet, TOP[b][where] > wet; both, either = (A & B).sum(), (A | B).sum(); pc = lambda p, q: round(float(p / max(q, 1) * 100), 2)
    return dict(flooded_m2_map=round(float(A.sum() * M2)), flooded_m2_scan=round(float(B.sum() * M2)), missed_pct=pc((B & ~A).sum(), B.sum()), false_pct=pc((A & ~B).sum(), A.sum()), overlap_pct=pc(both, either), typical_depth_gap_cm=round(float(np.median(abs(TOP[a][where] - TOP[b][where])[A | B])) * 100, 1) if either else 0)


PAIRS = [("main", "map10", "scan"), ("main", "map1", "scan"), ("100-year storm", "map10 100-year", "scan 100-year"), ("100-year storm", "map1 100-year", "scan 100-year"),
         ("noise: half the scan's points against the other half", "halfA", "halfB"), ("noise: gaps filled from the federal map", "scanfill", "scan"), ("noise: finer mesh, scan", "scan fine", "scan"), ("noise: finer mesh, national map", "map10 fine", "map10"), ("finer mesh", "map10 fine", "scan fine"), ("gaps filled from the federal map", "map10", "scanfill"),
         ("cause: the scan averaged to 1 m", "scan1", "scan"), ("cause: the scan averaged to 10 m", "scan10", "scan"), ("cause: national map plus the scan's fine shape", "map10fine", "scan"), ("national map for the surroundings too", "map10all", "scan"),
         *[(t, f"map10 {k}", f"scan {k}") for k, t in dict(rough="rougher ground, Manning 0.03", drains="drains take 18 mm an hour everywhere", basins="made-up catch basins every 30 m", alone="no water from the streets around").items()]]


STEP, SIDE, SHOW, TIMES = .4, 58., ("map10", "map1", "scan"), range(0, 61, 2)
def pack():
    """What the page loads: one gzipped file of heights and depths on a 0.4 m grid. Depth is in 2 mm steps."""
    n = int(2 * SIDE / STEP); a = (np.arange(n) + .5) * STEP - SIDE; x, y = np.meshgrid(a, a); at = [(y + HALF) / CELL - .5, (x + HALF) / CELL - .5]; get = lambda v: map_coordinates(v.astype("f4"), at, order=1); r = np.hypot(x, y)
    open_ = get(~walls) > .5; kind = np.where(~open_ | (r > SIDE), 0, np.where(get(road()) > .5, 1, 2)) + 4 * ((r < 50) & open_); kind = kind + 8 * (get(distance_transform_edt(~walls) * CELL) < 2); wet = lambda v: np.clip(np.round(np.where(open_ & (r < SIDE), get(v), 0) / .002), 0, 255).astype("u1").tobytes()
    raw = [np.round(get(G["scan"]) * 1000).astype("<i2").tobytes(), kind.astype("u1").tobytes()]
    for k in SHOW: raw.append(wet(TOP[k]))
    for k in SHOW:
        run = load(k)
        for t in TIMES: raw.append(wet(onto(run, run["frames"][t].astype("f4"))))
    with open(OUT / "water.bin.gz", "wb") as h: h.write(gzip.compress(b"".join(raw), 9, mtime=0))
    blocks = []                                                     # plain boxes to stand behind the scanned fronts, 1.6 m inside the city outline
    for b in S.buildings():
        c = np.array(b["ring"]); p = shapely.Polygon(np.stack(xy(*S.lonlat(c[:, 0], -c[:, 1])), 1)).buffer(0)
        if p.distance(shapely.Point(0, 0)) > 75: continue
        for g in getattr(q := p.buffer(-1.6, join_style="mitre").simplify(.3), "geoms", [q]):
            if g.area > 10: blocks.append(dict(ring=np.round(np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1], 2).tolist(), top=round(b["top"] - .4, 1)))      # the two frames' zeros are 0.40 m apart
    q = {k: {w: compare(k, "scan", where=m) for w, m in (("all", score), ("sidewalk", walk), ("road", street))} for k in ("map10", "map1")}
    (OUT / "water.json").write_text(json.dumps(dict(about="Simulated water in Davis Square, 10-year one-hour storm. water.bin.gz: ground in mm (int16), kind (uint8: 1 road, 2 sidewalk, +4 counted, +8 within 2 m of a building), then depth in 2 mm steps (uint8): the deepest for each ground, then every ground at every time", n=n, step=STEP, side=SIDE, grounds=SHOW, minutes=list(TIMES), rain_mm_per_hour=storm(10).round(1).tolist(), rain_mm=round(float(storm(10).sum() / 12), 1), compare=q, buildings=blocks), separators=(",", ":"))); print("page data", (OUT / "water.bin.gz").stat().st_size / 1e6, "MB")


def main():
    rows = []
    for why, a, b in PAIRS:
        if a not in TOP or b not in TOP: print("not run yet:", a, "|", b); continue
        for wet in (.05, .03, .075, .1) if why == "main" else (.05,):
            q = compare(a, b, wet); w = compare(a, b, wet, walk); s = compare(a, b, wet, street); f = compare(a, b, wet, front)
            rows.append(dict(why=why, map=a, scan=b, flooded_means_cm=round(wet * 100, 1), **q, sidewalk_flooded_m2_map=w["flooded_m2_map"], sidewalk_flooded_m2_scan=w["flooded_m2_scan"], sidewalk_missed_pct=w["missed_pct"], sidewalk_false_pct=w["false_pct"], road_flooded_m2_map=s["flooded_m2_map"], road_flooded_m2_scan=s["flooded_m2_scan"], fronts_flooded_m2_map=f["flooded_m2_map"], fronts_flooded_m2_scan=f["flooded_m2_scan"])); print(" | ".join(str(v) for v in rows[-1].values()))
    with open(OUT / "comparisons.csv", "w", newline="") as h: w = csv.DictWriter(h, rows[0].keys()); w.writeheader(); w.writerows(rows)
    runs = []
    for k in TOP: r = load(k); t, rain, held, left = r["balance"][-1]; runs.append(dict(run=k, triangles=len(r["area"]), minutes=round(t / 60), rain_m3=round(rain, 1), on_the_ground_m3=round(held, 1), left_m3=round(left, 1), unaccounted_pct=f"{(rain - held - left) / rain * 100:.1e}", worst_minute=int(np.argmax([(onto(r, f.astype('f4')) > WET)[score].sum() for f in r["frames"]]))))
    with open(OUT / "runs.csv", "w", newline="") as h: w = csv.DictWriter(h, runs[0].keys()); w.writeheader(); w.writerows(runs)
    for r in runs: print(r)
    return rows
def chart():
    for f in (ROOT.parent / ".cache/fonts").glob("Inter*.ttf"): font_manager.fontManager.addfont(f)
    plt.rcParams.update({"font.family": "Inter", "font.size": 15}); INK, SOFT = "#111111", "#666666"; q = compare("map10", "scan"); R = 50; fig = plt.figure(figsize=(16, 9), dpi=120, facecolor="white")
    fig.text(.045, .925, TITLE, size=33, weight=600, color=INK); fig.text(.045, .878, SUBTITLE.format(**{k: round(v) for k, v in q.items()}), size=17, color=SOFT)
    water = LinearSegmentedColormap.from_list("w", ["#cfe6f5", "#5aa7dd", "#1766c2", "#0b2f6b"]); ring = np.hypot(X, Y) < R; ink = ListedColormap(["#ededeb"]); wall = ListedColormap(["#c9c8c4"]); ext = (-HALF, HALF) * 2
    z = np.where(G["inside"], np.nan, G["scan"]); gy, gx = np.gradient(z, CELL); lines = np.where(ring & (np.hypot(gx, gy) > .28) & ~walls, 1., np.nan)
    A, B = TOP["map10"], TOP["scan"]; gap = np.full(X.shape, np.nan); a, b = (A > WET) & score, (B > WET) & score; gap[a & b] = 0; gap[b & ~a] = 1; gap[a & ~b] = 2
    for i, (v, name, note) in enumerate(((A, "National map", f"Ground heights every 10 m. {q['flooded_m2_map']:,} m² flood."), (B, "LiDAR point cloud", f"Curbs and gutters included. {q['flooded_m2_scan']:,} m² flood."), (gap, "The gap", "Where the two disagree"))):
        x = .045 + i * .3083; ax = fig.add_axes([x, .195, .2935, .5218]); ax.set_xlim(-R - .5, R + .5); ax.set_ylim(-R - .5, R + .5); ax.axis("off"); ax.imshow(np.where(ring, 1., np.nan), extent=ext, origin="lower", cmap=ink); ax.imshow(np.where(ring & walls, 1., np.nan), extent=ext, origin="lower", cmap=wall)
        if i < 2: im = ax.imshow(np.where(score & (v > WET), v * 100, np.nan), extent=ext, origin="lower", cmap=water, vmin=5, vmax=20, interpolation="nearest")
        else: ax.imshow(v, extent=ext, origin="lower", cmap=ListedColormap(["#5aa7dd", "#d81f54", "#f2a614"]), vmin=-.5, vmax=2.5, interpolation="nearest")
        ax.imshow(lines, extent=ext, origin="lower", cmap=ListedColormap(["#8f8d88"]), interpolation="nearest", alpha=.55 if i else .3)
        fig.text(x, .795, name, size=21, weight=600, color=INK); fig.text(x, .758, note, size=15, color=SOFT)
    c = fig.add_axes([.052, .148, .17, .016]); cb = fig.colorbar(im, cax=c, orientation="horizontal"); cb.outline.set_visible(False); cb.set_ticks([5, 10, 15, 20]); cb.set_ticklabels(["5 cm", "10", "15", "20 or more"]); c.tick_params(length=0, labelsize=13, labelcolor=SOFT)
    x = .045 + 2 * .3083
    for col, t, w in (("#5aa7dd", "Both flood", .078), ("#d81f54", "The map misses it", .118), ("#f2a614", "Only on the map", 0)): fig.text(x, .143, "●", size=15, color=col, family="DejaVu Sans"); fig.text(x + .013, .144, t, size=14, color=SOFT); x += w
    fig.text(.045, .035, f"Seen from above, 100 m across. Deepest water at each spot in a 10-year, one-hour storm ({storm(10).sum() / 12:.0f} mm). Grey shapes are buildings.\nA simulation in ANUGA, not a measurement. 3D street: OpenStreet3D, built by Cyvl and contributors (CC BY 4.0).", size=12.5, color=SOFT, linespacing=1.6)
    fig.savefig(ROOT / "media/chart.png"); plt.close(fig)
TITLE, SUBTITLE = "Same storm. Same street. Different puddles.", "Simulated rain in Davis Square, Somerville. The national map misses {missed_pct}% of the ground that floods on the LiDAR scan."


if __name__ == "__main__": main(); pack(); chart()
