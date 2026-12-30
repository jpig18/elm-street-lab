"""The worlds the robot learns and drives in: ground height and distance to the nearest obstacle, on a 5 cm grid.

All worlds are the same 132 m of Elm Street, with the same building outlines, the same directions and the same robot.
  empty          flat ground and buildings. Nothing else
  boxes          empty, plus random boxes: as many as the real street has objects, in the same sizes          <- the plain version
  boxes+curbs    boxes, plus a textbook road: straight curbs of random height, and a ramp somewhere near each crossing
  objects        the real objects of Elm Street on flat ground, plus a few random boxes
  curbs          the real ground of Elm Street, with random boxes for objects
  street         the real ground and the real objects, plus a few random boxes                               <- the full street
Run it to draw them: python src/world.py"""
import sys, json
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
ROOT = Path(__file__).parents[1]; sys.path.insert(0, str(ROOT.parent / "common"))
import shapely, street as S

R, X0, X1, Z0, Z1 = .05, -92., 48., -13., 13.
x = np.arange(round((X1 - X0) / R)) * R + X0 + R / 2; z = np.arange(round((Z1 - Z0) / R)) * R + Z0 + R / 2; X, Z = np.meshgrid(x, z)
SPLIT = -18.6                                                          # the middle of the side street: west of it, east of it
HALVES = dict(west=(-88., SPLIT), east=(SPLIT, 44.))
CROSSINGS = dict(west=(-85.56, -26.06), east=(-9.75,))                 # Somerville's open crosswalk layer, not moved to line up with the ramps
CLEAR = .42                                                            # half the robot's width, .335 m, and some air
MODES = ("empty", "boxes", "boxes+curbs", "objects", "curbs", "street")
col = lambda a: np.clip(((np.asarray(a) - X0) / R).astype(int), 0, len(x) - 1); row = lambda a: np.clip(((np.asarray(a) - Z0) / R).astype(int), 0, len(z) - 1)


@lru_cache
def outlines():
    """Building outlines, filled."""
    un = shapely.unary_union(S.footprints()); shapely.prepare(un); return shapely.contains_xy(un, X, -Z)
@lru_cache
def real():
    """Ground height, objects and walls of the real street."""
    H, occ = S.height(X, Z), S.free(X, Z) < .05; open_, _ = nd.label(~occ & ~outlines()); keep = open_ == open_[row(0.), col(-40.)]      # what you can walk to from the middle of the road
    solid = ~keep; lab, n = nd.label(solid); walls = np.unique(lab[outlines() & solid]); wall = solid & (np.isin(lab, walls[walls > 0]) | (abs(Z) > 10.8)); return H, solid & ~wall, wall
def distance(occ): return np.minimum(nd.distance_transform_edt(~occ) * R, 2.55)


@lru_cache
def middle():
    """The walking map: the middle of each sidewalk, smoothed, as a phone would draw it. No objects, no ramps."""
    H, _, _ = real(); out = {}
    for side in (-1, 1):
        m = []
        for i in range(0, len(x), 20):
            c = abs(z[(z * side > 1) & (H[:, i] > -.02)]); f = abs(z[(z * side > 1) & outlines()[:, i]]); m.append(((c.min() if len(c) else 6.) + (f.min() if len(f) else 9.)) / 2)
        m = np.array(m); m = np.where((m > 4) & (m < 9.5), m, np.nan); g = np.arange(len(m)); m = np.interp(g, g[~np.isnan(m)], m[~np.isnan(m)]); out[side] = side * nd.gaussian_filter1d(m, 4, mode="nearest")
    return out
def mid(px, side): return float(np.interp(px, x[::20], middle()[side]))


def route(a, b, cross=None, off=0.):
    """Directions from a to b: along the middle of the sidewalk, over the road at a crosswalk. Straight lines, as [x, z] points."""
    sa, sb = np.sign(a[1]), np.sign(b[1]); p = [tuple(a)]
    along = lambda u, v, s: [(q, mid(q, s) + off) for q in np.linspace(u, v, max(2, int(abs(v - u) / 2) + 1))]
    if sa == sb: p += along(a[0], b[0], sa)
    else: p += along(a[0], cross, sa) + along(cross, b[0], sb)
    p.append(tuple(b)); p = np.array(p); keep = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > .05]; return p[keep]
length = lambda p: float(np.hypot(*np.diff(np.asarray(p), axis=0).T).sum())
def best_route(a, b, half, shift=0., off=0.):
    if np.sign(a[1]) == np.sign(b[1]): return route(a, b, off=off)
    return min((route(a, b, c + shift, off) for c in CROSSINGS[half]), key=length)


@lru_cache
def doors(half):
    """Spots about a metre out from a building front where the robot fits, every metre."""
    H, obj, wall = real(); D = distance(obj | wall); ok, _ = nd.label((D > CLEAR) & (H > -.02)); road_side = [ok[row(mid(-60, -1)), col(-60.)]]; lo, hi = HALVES[half]; out = []
    for side in (-1, 1):
        for a in np.arange(lo + (5 if half == "west" else 6.6), hi - (6 if half == "west" else 3.4), 1.):
            q = np.abs(z[(z * side > 2) & wall[:, col(a)]]); 
            if not len(q): continue
            for out_by in (1., .8, 1.2, 1.5):
                b = side * (q.min() - out_by)
                if D[row(b), col(a)] >= .5 and H[row(b), col(a)] > -.02: out.append((round(float(a), 2), round(float(b), 2))); break
    return out


@lru_cache
def objects(half):
    """Width and depth of every real object on the half, for the random boxes."""
    _, obj, _ = real(); lo, hi = HALVES[half]; lab, n = nd.label(obj[:, col(lo):col(hi)], np.ones((3, 3))); return [((s[1].stop - s[1].start) * R, (s[0].stop - s[0].start) * R) for s in nd.find_objects(lab) if (s[1].stop - s[1].start) * R < 4]


def edge(G, half):
    """Away from the edge of the curb, so that all six wheels stay on the sidewalk."""
    g = G[:, col(HALVES[half][0]):col(HALVES[half][1])]; return True if np.ptp(g) == 0 else (g > -.02) & (distance(nd.maximum_filter(g, 5) - nd.minimum_filter(g, 5) > .06) > .25)
def walkable(occ, half, safe):
    """Which doors can reach each other without leaving the sidewalk: a number for each door, the same number if they connect."""
    a, b = col(HALVES[half][0]), col(HALVES[half][1]); ok = (distance(occ[:, a:b]) > CLEAR) & safe
    d = doors(half); lab, _ = nd.label(ok[::2, ::2]); return lab[row([q[1] for q in d]) // 2, (col([q[0] for q in d]) - a) // 2]


def add_boxes(occ, half, n, rng, G):
    """Drop n boxes on the sidewalks, never cutting off doors that could reach each other before."""
    occ = occ.copy(); lo, hi = HALVES[half]; sizes = objects(half); safe = edge(G, half); base = walkable(occ, half, safe)
    for _ in range(n):
        for _ in range(20):
            w, h = sizes[rng.integers(len(sizes))]; w, h = (h, w) if rng.random() < .5 else (w, h); side = rng.choice((-1, 1)); cx = rng.uniform(lo + 1, hi - 1); cz = mid(cx, side) + rng.uniform(-1.9, 1.9)
            i, j = slice(col(cx - w / 2), col(cx + w / 2) + 1), slice(row(cz - h / 2), row(cz + h / 2) + 1); t = occ.copy(); t[j, i] = True; L = walkable(t, half, safe)
            if ((L > 0) | (base == 0)).all() and all(len(set(L[base == k])) == 1 for k in set(base) - {0}): occ = t; break
    return occ


def make(mode, half, k):
    """One world: ground height and distance to the nearest obstacle over the whole grid. k is the number of the random layout. Kept in build/worlds."""
    f = ROOT / f"build/worlds/{mode}_{half}_{k}.npz"; f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists(): G, D = build(mode, half, k); np.savez_compressed(f, G=np.round(G * 1000).astype("i2"), D=np.round(D * 100).astype("u1"))
    q = np.load(f); return q["G"] / 1000., q["D"] / 100.


def build(mode, half, k):
    rng = np.random.default_rng(1000 * (half == "east") + k); H, obj, wall = real(); lo, hi = HALVES[half]; plain = outlines() | (abs(Z) > 11.5); n = len(objects(half))
    if mode in ("empty", "boxes"): G = np.zeros_like(H); occ = plain
    elif mode == "boxes+curbs":
        up = rng.uniform(.10, .18); c = {-1: 5.3 + rng.uniform(-.7, .7), 1: 6.3 + rng.uniform(-.7, .7)}; G = np.where((Z > -c[-1]) & (Z < c[1]), -up, 0.); occ = plain
        for cx in CROSSINGS[half]:
            for s in (-1, 1): q = cx + rng.uniform(-1.5, 1.5); wide = rng.uniform(.6, 1.); r = rng.uniform(1.2, 1.8); t = np.clip((abs(Z) - c[s]) / r, 0, 1); G = np.where((abs(X - q) < wide) & (Z * s > 0) & (abs(Z) >= c[s]), -up * (1 - t), G)
    elif mode == "objects": G = np.zeros_like(H); occ = obj | wall
    elif mode == "curbs": G = H; occ = wall
    elif mode == "street": G = H; occ = obj | wall
    occ = occ.copy(); G = G.copy()                                     # cut the world at the split, so training never sees the other half
    if half == "west": c = col(SPLIT); G[:, c:] = G[:, c - 1:c]; occ[:, c:] = plain[:, c:]
    else: c = col(SPLIT); G[:, :c] = G[:, c:c + 1]; occ[:, :c] = plain[:, :c]
    if mode in ("boxes", "boxes+curbs", "curbs"): occ = add_boxes(occ, half, n, rng, G)
    if mode in ("objects", "street"): occ = add_boxes(occ, half, n // 5, rng, G)
    return G, distance(occ)


def rectangles(occ):
    """Cover the obstacle squares with rectangles, for the physics engine: (cx, cz, hx, hz)."""
    left = occ.copy(); out = []
    for j in range(left.shape[0]):
        i = 0
        while i < left.shape[1]:
            if not left[j, i]: i += 1; continue
            e = i
            while e < left.shape[1] and left[j, e]: e += 1
            f = j + 1
            while f < left.shape[0] and left[f, i:e].all(): f += 1
            left[j:f, i:e] = False; out.append((X0 + (i + e) / 2 * R, Z0 + (j + f) / 2 * R, (e - i) / 2 * R, (f - j) / 2 * R)); i = e
    return out


def deliveries(half, n=100):
    """The fixed test: n pairs of doors, at least 10 m of route apart. The same for every robot."""
    rng = np.random.default_rng(7 + (half == "east")); d = doors(half); out = []
    while len(out) < n:
        a, b = (d[i] for i in rng.choice(len(d), 2, replace=False)); p = best_route(a, b, half)
        if length(p) >= 10: out.append(dict(half=half, a=a, b=b, across=bool(a[1] * b[1] < 0), length=round(length(p), 1), route=p, heading=float(rng.uniform(-np.pi, np.pi)), seed=int(rng.integers(1 << 30))))
    return out


if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(7, 1, figsize=(26, 36))
    for a, (mode, half) in zip(ax, [("boxes", "west"), ("boxes+curbs", "west"), ("street", "west"), ("objects", "east"), ("curbs", "east"), ("street", "east"), ("empty", "east")]):
        H, D = make(mode, half, 3); a.imshow(np.where(D <= 0, np.nan, H), extent=(X0, X1, Z1, Z0), vmin=-.2, vmax=.1); a.set_title(f"{mode} {half}  doors {len(doors(half))}  objects {len(objects(half))}")
        for q in deliveries(half)[:12]: a.plot(*q["route"].T, lw=1); 
        a.plot(*np.array(doors(half)).T, "r.", ms=3); a.set_xlim(*(HALVES[half][0] - 3, HALVES[half][1] + 3)); a.set_ylim(12, -12)
    plt.tight_layout(); plt.savefig(ROOT / "build/worlds.png", dpi=50); print({h: (sum(q["across"] for q in deliveries(h)), np.mean([q["length"] for q in deliveries(h)])) for h in HALVES})
