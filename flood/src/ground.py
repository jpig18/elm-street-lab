"""Three versions of the same ground, on one 0.2 m grid, in the scan's own frame: x east, y north, z up, metres, 0,0 in the middle of Davis Square.

  map10   the national elevation map, 1/3 arc-second (about 10 m), what most tools use by default
  map1    the best federal map, 1 m, from a 2021 flight
  scan    OpenStreet3D's street LiDAR, with the curbs
"""
import json, sys
from functools import lru_cache
from pathlib import Path
import numpy as np, pyproj, shapely
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_closing, grey_opening, map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import Point, Polygon
ROOT = Path(__file__).parents[1]; sys.path.insert(0, str(ROOT.parent / "common"))
import street as S
BUILD, DATA, OUT = ROOT / "build", ROOT / "data", ROOT / "results"
CELL, HALF = .2, 134.                 # grid spacing, half width
N = int(2 * HALF / CELL); AX = (np.arange(N) + .5) * CELL - HALF
SCAN_R, SCORE_R, OUTER_R = 58., 50., 130.     # the scan is used to 58 m (blended over the last 4), scored to 50, and the storm falls to 130
INFO = json.loads(S.fetch("blocks/davis-square.json")); LON0, LAT0 = INFO["origin"]
_p = np.radians(LAT0); _e = .00669438; _k = 1 - _e * np.sin(_p) ** 2; MX, MY = np.radians(6378137 / np.sqrt(_k) * np.cos(_p)), np.radians(6378137 * (1 - _e) / _k ** 1.5)
def lonlat(x, y): return LON0 + np.asarray(x) / MX, LAT0 + np.asarray(y) / MY
def xy(lon, lat): return (np.asarray(lon) - LON0) * MX, (np.asarray(lat) - LAT0) * MY


@lru_cache
def points():
    raw = np.frombuffer(S.fetch("blocks/davis-square.bin"), "u1").reshape(-1, 12); return raw[:, :6].copy().view("<i2") / 100., raw[:, 10]


@lru_cache
def buildings():
    """City outlines, plus the Davis T station entrance, which the city layer doesn't have. Walls in every version.
    The entrance also covers the stairwell, a 3 m hole in the 1 m federal map that would swallow water."""
    out = []
    for q in S.footprints():
        c = np.array(q.exterior.coords); out.append(Polygon(np.stack(xy(*S.lonlat(c[:, 0], -c[:, 1])), 1)).buffer(0))
    out.append(Polygon([(-13.2, 38.5), (-11.6, 43.2), (14.6, 35.2), (13.2, 28.6), (-8.0, 34.6)]))
    return shapely.unary_union(out)


def federal(name, x, y):
    d = np.load(DATA / f"{name}.npz"); a, _, x0, _, e, y0 = d["transform"]; u, v = pyproj.Transformer.from_crs(4326, str(d["crs"]), always_xy=True).transform(*lonlat(x, y))
    return map_coordinates(d["z"].astype(float), [(v - y0) / e - .5, (u - x0) / a - .5], order=1, mode="nearest")


@lru_cache
def plane(): X, Y = np.meshgrid(AX, AX); return federal("dem1", X, Y)


def scan_ground(pick=None, fill="near"):
    """Ground points to a grid: median per cell, drop what isn't ground, fill the gaps, smooth by 15 cm. Returns heights and which cells were seen.
    Gaps: up to 1 m from a point take their neighbours' height. Further than that, the federal 1 m map. fill="map" uses the federal map for every gap."""
    p, k = points(); m = (k == 2) & (np.hypot(p[:, 0], p[:, 1]) < SCAN_R + 2)
    if pick is not None: m = m & pick
    p = p[m]; i = np.floor((p[:, 0] + HALF) / CELL).astype(int); j = np.floor((p[:, 1] + HALF) / CELL).astype(int); c = j * N + i
    o = np.lexsort((p[:, 2], c)); c, h = c[o], p[o, 2]; u, a, n = np.unique(c, return_index=True, return_counts=True); z = np.full(N * N, np.nan); z[u] = (h[a + (n - 1) // 2] + h[a + n // 2]) / 2; z = z.reshape(N, N); one = plane(); datum = np.nanmedian(one - z); one = one - datum
    odd = abs(z - one) > .3; z[odd] = np.nan            # more than 30 cm off the federal map: doorsteps, wall feet, things behind glass. A curb is half that
    # Reflections under cars leave points 20 to 40 cm below the road, mixed in with good ones. A closing 1 m wide keeps gutters, which are open on one side, and finds those.
    f = _fill(z); stray = (grey_closing(f, (5, 5)) - f > .08) & np.isfinite(z); z[stray] = np.nan
    f = _fill(z); high = (f - grey_opening(f, (7, 7)) > .25) & np.isfinite(z); z[high] = np.nan      # feet, wheels, posts
    seen = np.isfinite(z); far = distance_transform_edt(~seen) * CELL; near = np.clip(2 - far, 0, 1) if fill == "near" else seen.astype(float)
    return gaussian_filter(_fill(z) * near + one * (1 - near), .15 / CELL), seen, dict(cells=int((seen | stray | high | odd).sum()), dropped_under=int(stray.sum()), dropped_over=int(high.sum()), dropped_odd=int(odd.sum()))


def _fill(z):
    ok = np.isfinite(z); j, i = np.nonzero(ok); jj, ii = np.nonzero(~ok); near = np.hypot(AX[ii], AX[jj]) < SCAN_R + 4; jj, ii = jj[near], ii[near]; out = z.copy()
    v = LinearNDInterpolator(np.stack([i, j], 1), z[ok])(ii, jj); bad = np.isnan(v); v[bad] = NearestNDInterpolator(np.stack([i, j], 1), z[ok])(ii[bad], jj[bad]); out[jj, ii] = v; out[~np.isfinite(out)] = 0; return out


def main():
    BUILD.mkdir(exist_ok=True); X, Y = np.meshgrid(AX, AX); R = np.hypot(X, Y); one, ten = plane(), federal("dem10", X, Y)
    walls = buildings(); shapely.prepare(walls); inside = shapely.contains_xy(walls, X, Y); z, seen, info = scan_ground()
    score = (R < SCORE_R) & ~inside; both = seen & score
    # The scan's zero is not sea level. One constant ties it to the federal survey.
    datum = float(np.median((one - z)[both])); w = np.clip((SCAN_R - R) / 4, 0, 1); mix = lambda v: v * w + (one - datum) * (1 - w)
    rng = np.random.default_rng(1); half = rng.random(len(points()[0])) < .5
    def coarse(v, size):                     # the scan averaged into squares, then drawn as a smooth map: the same survey, less detail
        s = int(round(size / CELL)); n = N // s * s; g = np.where(R < SCAN_R, v, one - datum); b = g[:n, :n].reshape(n // s, s, n // s, s).mean((1, 3)); q = (np.arange(N) + .5) / s - .5; return map_coordinates(b, np.meshgrid(q, q, indexing="ij"), order=1, mode="nearest")
    G = dict(map10=mix(ten - datum), map1=one - datum, scan=mix(z), halfA=mix(scan_ground(half)[0]), halfB=mix(scan_ground(~half)[0]), scan1=mix(coarse(z, 1.)), scan2=mix(coarse(z, 2.)), scan10=mix(coarse(z, 10.)), map10all=ten - datum)
    G["map10fine"] = mix(ten - datum + z - coarse(z, 10.))                                  # the coarse map with the scan's fine shape (curbs, gutters) laid on top
    G["scanfill"] = mix(scan_ground(fill="map")[0])                                          # every gap filled from the federal map instead
    np.savez_compressed(BUILD / "ground.npz", seen=seen, score=score, inside=inside, **{k: v.astype("f4") for k, v in G.items()})
    d = {k: (G[k] - G["scan"])[both] for k in ("map10", "map1")}
    far = distance_transform_edt(~seen) * CELL
    info |= dict(datum_m=round(datum, 3), scored_m2=round(float(score.sum()) * CELL ** 2), filled_pct=round(float((score & ~seen).sum() / score.sum() * 100), 1), filled_over_half_metre_from_a_point_pct=round(float((score & (far > .5)).sum() / score.sum() * 100), 1),
        difference_cm={k: dict(median=round(float(np.median(v)) * 100, 1), typical=round(float(np.median(abs(v))) * 100, 1), p95=round(float(np.percentile(abs(v), 95)) * 100, 1)) for k, v in d.items()}, halves_typical_cm=round(float(np.median(abs(G["halfA"] - G["halfB"])[both])) * 100, 2))
    OUT.mkdir(exist_ok=True); (OUT / "ground.json").write_text(json.dumps(info, indent=1)); print(json.dumps(info, indent=1))
if __name__ == "__main__": main()
