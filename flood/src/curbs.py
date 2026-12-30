"""Which ground is road and which is sidewalk, and where made-up catch basins go. Needs build/ground.npz. Run: python src/curbs.py"""
import json
from functools import lru_cache
import numpy as np, shapely
from scipy.ndimage import binary_dilation, label, map_coordinates, median_filter
from ground import AX, BUILD, CELL, DATA, HALF, xy


# Drawn by hand from the scan: curbs the city layer misses (the busway) and short links from the end of a line to the next wall.
JOINS = [[(-20.8, 3.4), (-22.8, 4.6)], [(-17, -4.6), (-18, -5.5)], [(-8.3, -28), (-10.5, -27.8)], [(34.8, 43.4), (38, 46.5)], [(27.4, 26), (31, 20.8)], [(25, 15), (28, 15.2), (31, 13), (31.2, 9)],
         [(6.8, -34.2), (8, -33.5), (10, -28.5), (13, -23), (18, -17.8), (23, -15.2)], [(33.5, -23.6), (31, -21.3), (25, -23.2), (18.5, -29), (14.8, -36), (14.2, -41)]]


@lru_cache
def lines():
    """The city curb lines, each point moved up to 1.5 m sideways to where the scan steps up most. A running median keeps the line straight across ramps."""
    z = np.load(BUILD / "ground.npz")["scan"]; at = lambda x, y: map_coordinates(z, [(y + HALF) / CELL - .5, (x + HALF) / CELL - .5], order=1); out = []
    for q in json.loads((DATA / "curbs.geojson").read_text())["features"]:
        g = shapely.geometry.shape(q["geometry"])
        for L in getattr(g, "geoms", [g]):
            L = shapely.LineString(np.stack(xy(*np.array(L.coords)[:, :2].T), 1)); s = np.arange(0, L.length, .25)
            if len(s) < 8: continue
            p = np.array([L.interpolate(v).coords[0] for v in s]); closed = np.hypot(*(p[0] - p[-1])) < 1; t = np.gradient(p, axis=0); t = np.stack([np.convolve(np.pad(t[:, k], 4, mode="edge"), np.ones(9) / 9, "valid") for k in (0, 1)], 1); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1)
            o = np.arange(-1.5, 1.51, .1); q3 = p[:, None] + n[:, None] * o[None, :, None]; up = lambda e: at(q3[..., 0] + n[:, None, 0] * e, q3[..., 1] + n[:, None, 1] * e); step = up(.2) - up(-.2); side = np.sign(np.median(step[np.arange(len(s)), abs(step).argmax(1)])); step = step * side - .01 * abs(o)
            m = o[step.argmax(1)]; m[step.max(1) < .05] = np.nan; ok = np.isfinite(m); m = np.interp(s, s[ok], m[ok]) if ok.sum() > 3 else np.zeros(len(s)); m = median_filter(m, 13, mode="nearest"); inside = np.hypot(*p.T) < 58
            out.append(dict(p=p + n * (m * inside)[:, None], closed=closed, road=-n * side))         # road: which way the road is
    return out


@lru_cache
def road():
    """True on the road, on the 0.2 m grid. Everything the middle of the square connects to without crossing a curb line."""
    bar = np.zeros((len(AX),) * 2, bool)
    for q in lines() + [dict(p=np.array(j, float), closed=False) for j in JOINS]:
        p = np.concatenate([q["p"], q["p"][:1]]) if q["closed"] else q["p"]; d = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / .05))) for a, b in zip(p[:-1], p[1:])]); i = ((d + HALF) / CELL).astype(int).clip(0, len(AX) - 1); bar[i[:, 1], i[:, 0]] = True
    g = np.load(BUILD / "ground.npz"); X, Y = np.meshgrid(AX, AX); lab, _ = label(~binary_dilation(bar) & ~g["inside"] & (np.hypot(X, Y) < 60)); k = lab[int((0 + HALF) / CELL), int((8 + HALF) / CELL)]; return binary_dilation(lab == k)


def inlets(every=30.):
    out = []
    for q in lines():
        p = q["p"] + q["road"] * .35
        for i in range(int(every / 2 / .25), len(p), int(every / .25)):
            if np.hypot(*p[i]) < 128: out.append(tuple(p[i]))
    return out


if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    g = np.load(BUILD / "ground.npz"); z = np.where(g["inside"], np.nan, g["scan"]); gy, gx = np.gradient(z, CELL); f = plt.figure(figsize=(14, 14)); a = f.add_axes([.03, .03, .95, .95]); a.imshow(np.clip(.5 + gx * 1.5 - gy * 1.5, 0, 1), origin="lower", extent=(-HALF, HALF) * 2, cmap="gray"); a.imshow(np.where(road(), 1., np.nan), origin="lower", extent=(-HALF, HALF) * 2, cmap="cool", alpha=.25)
    for q in lines(): a.plot(*q["p"].T, "b", lw=1)
    for q in JOINS: a.plot(*np.array(q).T, "m", lw=1)
    a.plot(*np.array(inlets()).T, "ro"); a.set_xlim(-60, 60); a.set_ylim(-60, 60); f.savefig(BUILD / "curbs.png", dpi=70)
    s = g["score"]; print("road m2", (road() & s).sum() * CELL ** 2, "sidewalk m2", (~road() & s).sum() * CELL ** 2, "inlets", len(inlets()))
