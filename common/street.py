"""Elm Street for simulators: the open 3D model, the open LiDAR scan next to it, and the plain version most studies use.

Local frame: X along Elm Street (compass 333.9 degrees, true north), Y to its left, Z up, in metres.
OpenStreet3D's browser library uses x, y (up), z (right), so (X, Y, Z) = (x, -z, y). `x` and `z` below always mean the library's.

  full street     groups(), crowns(), trunks()     storefronts, windows, signs, poles, trees, each with its material
  buildings only  boxes(elm=True)                  each building is its outline raised to one flat height
  both            boxes(elm=False), ground_ring()  the blocks around it, from city outlines and federal LiDAR
  scan()          the street LiDAR of Davis Square, 2 million points. It covers x = 48 to 188, the next stretch of Elm Street,
                  and does NOT overlap the modelled block (x = -88 to 44).

Know this before you simulate: the model's ground is tidied up. Sidewalks are flat at 0 and the road has a smooth crown. Curbs, ramps and
widths are real. If your answer depends on centimetres of real ground (water, wheels, slopes), use scan().
"""
import gzip, io, json, urllib.request
from functools import lru_cache
from pathlib import Path
import numpy as np, shapely, trimesh
from PIL import Image
from shapely import contains_xy
from shapely.geometry import Polygon

HERE = Path(__file__).parent
CACHE, DATA = HERE.parent / ".cache", HERE / "data"
SITE = "https://openstreet3d.org/v1/"
BLOCK = (-88, 44)            # the 132 m modelled in detail
LIFT = 0.07                  # model ground against federal LiDAR, median over the block
AZIMUTH = 333.9              # compass direction of +X from true north (335.4 from the map grid's north)
LAT, LON = 42.3953, -71.1218   # the middle of the block, for sun and weather. Use lonlat() for positions
MATERIALS = dict(brick="brick", brickw="brick", brickr="brick", siding="wood", planks="wood", fabric="fabric", marble="marble", granite="marble")   # the rest is concrete


def fetch(path):
    f = CACHE / "os3d" / path
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": "python"})).read())
    return f.read_bytes()


model = lambda name: fetch(f"models/elm-street/{name}")


@lru_cache
def _raw(name): return json.loads(model(f"{name}.json")), gzip.decompress(model(f"{name}.bin.gz"))


def part(name, key, file="street"):
    index, raw = _raw(file); start, count, kind, scale = index[name][key]
    a = np.frombuffer(raw, kind, count, start)
    return a.astype(int) if key == "index" else a.astype(float) * (scale or 1)


def tri(name): return part(name, "position").reshape(-1, 3)[part(name, "index").reshape(-1, 3)]          # (n, 3, 3) in library axes
def local(p, lift=0.): p = np.asarray(p, float); return np.stack([p[..., 0], -p[..., 2], p[..., 1] + lift], -1)
def library(p): p = np.asarray(p, float); return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


# ---- Positions on the globe ----
_AX = np.array([-0.4166, 0.9091]) / np.hypot(-0.4166, 0.9091); _O = np.array([325353.2, 4695867.8])        # UTM 19N
@lru_cache
def _utm():
    import pyproj; return pyproj.Transformer.from_crs(4326, 32619, always_xy=True)
def lonlat(x, z):
    """Library x, z to longitude and latitude."""
    p = _O + np.multiply.outer(np.asarray(x, float), _AX) + np.multiply.outer(np.asarray(z, float), [_AX[1], -_AX[0]])
    return _utm().transform(p[..., 0], p[..., 1], direction="INVERSE")
def from_lonlat(lon, lat):
    """Longitude and latitude to library x, z."""
    e, n = _utm().transform(lon, lat); p = np.stack([np.asarray(e), np.asarray(n)], -1) - _O
    return p @ _AX, p @ [_AX[1], -_AX[0]]


# ---- The plain version ----
@lru_cache
def buildings(): return json.loads((DATA / "buildings.json").read_text())      # ring and holes in X, Y; foot and top in Z; elm marks the 11 that face the block
def footprints(elm=None): return [Polygon(r["ring"], r["holes"]).buffer(0) for r in buildings() if elm is None or r["elm"] == elm]
def boxes(elm=None, simplify=.05):
    out = []
    for r in buildings():
        if elm is not None and r["elm"] != elm: continue
        shape = Polygon(r["ring"], r["holes"]).buffer(0).simplify(simplify)
        for q in getattr(shape, "geoms", [shape]):
            if q.geom_type != "Polygon" or q.area < 4 or r["top"] - r["foot"] < 1.5: continue
            m = trimesh.creation.extrude_polygon(q, r["top"] - r["foot"] + 1, engine="earcut"); m.apply_translation([0, 0, r["foot"] - 1]); out.append(m.triangles)
    return np.concatenate(out)


# ---- The full street ----
def groups():
    """The model as {group: triangles (n, 3, 3)} in local axes. Groups are fronts_* (storefronts, walls, awnings) and things_* (poles, signs, benches, planters), ending in a material."""
    names = {v: k for k, v in json.loads(model("place.json"))["lay"].items()}; out = {}
    wall, lay = tri("wall"), part("wall", "lay").reshape(-1, 2)[part("wall", "index").reshape(-1, 3)[:, 0]].astype(int)
    loose = (lay[:, 1] == 0) & (abs(wall.mean(1)[:, 2]) < 7.6)
    for i, name in names.items():
        for where, m in (("things", (lay[:, 0] == i) & loose), ("fronts", (lay[:, 0] == i) & ~loose)):
            kind = "metal" if name == "plaster" and where == "things" else MATERIALS.get(name, "concrete")   # painted posts, hydrants, meters and boxes
            if m.any(): out.setdefault(f"{where}_{kind}", []).append(wall[m])
    out["fronts_glass"], out["fronts_metal"], out["things_signs_metal"] = [tri("glass")], [tri("mull")], [tri("sign")]
    far = tri("far"); at = far.mean(1); own = shapely.unary_union([q.buffer(1) for q in footprints(True)])   # sides, backs and roofs of the buildings that face the block
    out["fronts_backs_concrete"] = [far[contains_xy(own, at[:, 0], -at[:, 2]) & (far[..., 1].max(1) > .5)]]
    return {k: local(np.concatenate(v), LIFT) for k, v in out.items()}


def crowns():
    """Tree crowns as ellipsoids: centre c, radius r, half height h, all in metres. Positions and heights from the model, crown base and width from federal LiDAR."""
    return [dict(id=i, x=t["x"], z=t["z"], c=[t["x"], -t["z"], (t["crown_base"] + t["height"]) / 2 + LIFT], r=t["crown_radius"], h=(t["height"] - t["crown_base"]) / 2, base=t["crown_base"], top=t["height"], points=t["points"]) for i, t in enumerate(json.loads((DATA / "trees.json").read_text()))]
def trunks(radius=.16):
    out = []
    for t in crowns():
        m = trimesh.creation.cylinder(radius, t["base"] + 1, sections=10); m.apply_translation([t["x"], -t["z"], (t["base"] + 1) / 2]); out.append(m.triangles)
    return np.concatenate(out)


def ground_model(): return local(tri("ground"), LIFT)
def ground_ring(cut=True):
    """Federal LiDAR ground on a 2 m grid, 512 by 344 m. cut drops it under the modelled block."""
    g = np.load(DATA / "ground.npz"); X, Y = np.meshgrid(g["x"], g["y"], indexing="ij"); Z = g["z"] / 100.
    if cut: Z = np.where((X > -91.5) & (X < 47.5) & (abs(Y) < 13.5), np.minimum(Z, -.2) - .3, Z)
    v = np.stack([X, Y, Z], -1); a, b, c, d = v[:-1, :-1], v[1:, :-1], v[1:, 1:], v[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], -2).reshape(-1, 3, 3), np.stack([a, c, d], -2).reshape(-1, 3, 3)])


def mesh(tris):
    t = np.asarray(tris, float).reshape(-1, 3, 3); return trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3), process=False)


# ---- Ask the street, as the browser library does ----
@lru_cache
def _walk(): return np.asarray(Image.open(io.BytesIO(model("walk.png"))).convert("RGBA")).astype(float)
def _read(x, z, k):
    w = _walk(); u = np.clip((np.asarray(x, float) + 156) / .1 - .5, 0, w.shape[1] - 1.001); v = np.clip((np.asarray(z, float) + 16) / .1 - .5, 0, w.shape[0] - 1.001)
    i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    return (w[j, i, k] * (1 - a) + w[j, i + 1, k] * a) * (1 - b) + (w[j + 1, i, k] * (1 - a) + w[j + 1, i + 1, k] * a) * b
def height(x, z): return _read(x, z, 1) * .002 - .4      # ground height, library frame (no LIFT)
def free(x, z): return _read(x, z, 0) * .01              # distance to the nearest obstacle, up to 2.55 m
def road(x, z): return height(x, z) < -.035              # True on the road, False on the sidewalk


@lru_cache
def _fronts():
    wall, lay = tri("wall"), part("wall", "lay").reshape(-1, 2)[part("wall", "index").reshape(-1, 3)[:, 0]].astype(int)
    s = np.concatenate([wall[lay[:, 1] > 0], tri("glass")]).reshape(-1, 3); return s[abs(s[:, 2]) > 7]
def front(x, side):
    """How far the building front is from the middle of the street at x. side is -1 or 1 (the sign of z)."""
    s = _fronts(); q = abs(s[(np.sign(s[:, 2]) == side) & (abs(s[:, 0] - x) < 2), 2]); return float(np.percentile(q, 20)) - .3 if len(q) > 5 else 8.8


def cells(size=1.):
    """Squares where a person could stand in both versions: x, z (corner), y (ground), sidewalk (True or False)."""
    un = shapely.unary_union(footprints()); shapely.prepare(un); L = {(i, s): front(i + .5, s) for i in range(*BLOCK) for s in (-1, 1)}
    X, Z = np.meshgrid(np.arange(BLOCK[0], BLOCK[1], size), np.arange(-12, 12, size), indexing="ij"); x, z = X.ravel(), Z.ravel()
    l = np.array([L[int(np.floor(a)), -1] for a in x]); r = np.array([L[int(np.floor(a)), 1] for a in x])
    ok = (z >= -l) & (z + size <= r); ok[ok] = ~shapely.intersects(un, shapely.box(x[ok], -z[ok] - size, x[ok] + size, -z[ok])); x, z = x[ok], z[ok]
    y = height(x + size / 2, z + size / 2); return dict(x=x, z=z, y=y, sidewalk=y > -.035)


def records():
    """Cracks, damage, signs, ramps, curbs and trees from the model. k is the kind, g the outline as [x, z], p a point as [x, y, z]."""
    return json.loads(model("conditions.json"))


def scan():
    """The street LiDAR of Davis Square, 2 million points: x, z (library axes), h (height), kind (2 and 12 are ground), rgb. x is about 48 to 188."""
    f = CACHE / "scan.npz"
    if not f.exists():
        raw = np.frombuffer(fetch("blocks/davis-square.bin"), "u1").reshape(-1, 12); info = json.loads(fetch("blocks/davis-square.json")); p = raw[:, :6].copy().view("<i2") / 100.
        lon, lat = info["origin"]; s = np.radians(lat); e2 = .00669438; k = 1 - e2 * np.sin(s) ** 2
        x, z = from_lonlat(lon + np.degrees(p[:, 0] / (6378137 / np.sqrt(k) * np.cos(s))), lat + np.degrees(p[:, 1] / (6378137 * (1 - e2) / k ** 1.5)))
        np.savez(f, x=x.astype("f4"), z=z.astype("f4"), h=p[:, 2].astype("f4"), kind=raw[:, 10], rgb=raw[:, 6:9])
    return dict(np.load(f))


def city(layer):
    """An open Somerville layer near the block, such as streetlights, drains, poles or signs, as [(x, z, properties)] within 260 m."""
    out = []
    for q in json.loads(fetch(f"cities/somerville/{layer}.geojson"))["features"]:
        c = np.array(shapely.geometry.shape(q["geometry"]).centroid.coords[0]); x, z = from_lonlat(*c)
        if abs(x) < 260 and abs(z) < 172: out.append((round(float(x), 2), round(float(z), 2), q["properties"]))
    return out


if __name__ == "__main__":
    g = groups(); print({k: len(v) for k, v in g.items()}); print("boxes", len(boxes(True)), len(boxes(False)), "ring", len(ground_ring())); c = cells(); print("cells", len(c["x"]), "sidewalk", int(c["sidewalk"].sum()))
    s = scan(); print("scan x", s["x"].min(), s["x"].max(), "z", s["z"].min(), s["z"].max()); print("block middle", lonlat(-22, 0))
    for k in ("streetlights", "drains", "poles", "trees", "crosswalks"): q = [a for a in city(k) if BLOCK[0] - 5 < a[0] < BLOCK[1] + 5 and abs(a[1]) < 12]; print(k, [(a[0], a[1]) for a in q][:30])
