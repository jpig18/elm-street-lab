"""Build the solid street the wind flows around. Run: python src/scene.py

The 3D model goes through a shrink wrap: fill a grid of 0.25 m cubes from the sky down, call whatever the air cannot reach solid,
and turn that into a closed surface. A flow mesh needs a closed surface, and the 3D model is a pile of loose triangles.
"""
import sys
from pathlib import Path
import numpy as np, trimesh
from scipy import ndimage as nd
from skimage.measure import marching_cubes
ROOT = Path(__file__).parents[1]; sys.path.insert(0, str(ROOT.parent / "common"))
from street import *
BUILD = ROOT / "build"; (BUILD / "stl").mkdir(parents=True, exist_ok=True)
D = .25; LO = np.array([-108., -58., -1.]); N = np.array([700, 500, 64])            # the wrapped region: the 11 buildings that face the block, and the street between them
BUS = dict(x=(-44.2, -32.0), y=(3.35, 5.9), z=(.35, 3.2))                          # 12.2 m by 2.55 m, standing in the painted bus stop, facing -x. Local axes, so y = -z
GROUND = 4; MIN = .6                                                                          # things thinner than this in two directions (poles, posts, wires) are left out


def shell(tris):
    """Cubes that a surface passes through."""
    g = np.zeros(N, bool); t = np.asarray(tris, float); e = np.sqrt(((t - np.roll(t, 1, 1)) ** 2).sum(-1)).max(1)
    for n in np.unique(k := np.ceil(e / (D * .45)).astype(int) + 1):
        q = t[k == n]; u = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n
        for part in np.array_split(q, max(1, len(q) * len(u) // 4_000_000)):
            p = np.einsum("uk,tkc->utc", u, part).reshape(-1, 3); i = np.floor((p - LO) / D).astype(int); i = i[((i >= 0) & (i < N)).all(1)]; g[tuple(i.T)] = True
    return g


def pieces(tris):
    """Split triangles into connected pieces: a pole, a bench, a planter."""
    m = trimesh.Trimesh(tris.reshape(-1, 3), np.arange(len(tris) * 3).reshape(-1, 3), process=False); m.merge_vertices(digits_vertex=3)
    lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(m.faces)) if len(m.faces) else np.zeros(0, int)
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    f = m.faces; n = len(m.vertices); a = sp.coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)); lab = connected_components(a, False)[1][f[:, 0]]
    return [tris[lab == i] for i in range(lab.max() + 1)]


def air(solid, seal=1):
    """What the sky reaches. seal closes holes up to 2 * seal cubes wide first, so rooms behind open seams stay solid."""
    p = 2 * seal + 2; s = np.pad(solid, p); c = nd.binary_closing(s, nd.generate_binary_structure(3, 1), iterations=seal) if seal else s; c[:, :, :p + GROUND] = True
    lab, _ = nd.label(~c); out = lab == lab[0, 0, -1]; return out[p:-p, p:-p, p:-p]


def surface(solid):
    s = np.pad(solid, 2).astype("f4"); s = nd.gaussian_filter(s, .6); v, f, *_ = marching_cubes(s, .5); return trimesh.Trimesh((v - 2 + .5) * D + LO, f[:, ::-1])


def wrap():
    g = groups(); fronts = np.concatenate([v for k, v in g.items() if k.startswith("fronts") and "fabric" not in k]); solid = ~air(shell(fronts), 2)
    top = np.where(solid.any(2), N[2] - 1 - solid[:, :, ::-1].argmax(2), 0); x, y = [LO[i] + (np.arange(N[i]) + .5) * D for i in (0, 1)]
    face = np.array([[front(np.clip(a, -87, 43), s) for a in np.arange(LO[0], LO[0] + N[0] * D, 2)] for s in (1, -1)]).repeat(int(2 / D), 1)[:, :N[0]]       # library z = -y, so side 1 is y < 0
    deep = np.where(y[None] < 0, -y[None] - face[0][:, None], y[None] - face[1][:, None]) > 1.3
    solid |= (deep & (top * D + LO[2] > 2.5))[:, :, None] & (np.arange(N[2]) <= top[:, :, None])                                                             # behind the fronts, solid up to the model's roof
    for side in (1, -1):                                                          # and no hollow slots between a shop window and that mass
        j = np.flatnonzero(y * side > 7)[::side]; q = solid[:, j]; first = np.maximum.accumulate(q & (np.where(side < 0, -y[j], y[j])[None] > face[(side + 1) // 2][:, None])[:, :, None], 1); back = deep[:, j].argmax(1)
        hit = q[np.arange(N[0]), back]; solid[:, j] |= first & (np.arange(len(j))[None, :, None] <= back[:, None, None]) & hit[:, None]
    kept, left, loose = 0, 0, np.zeros(N, bool)
    for k, v in g.items():
        if not (k.startswith("things") or k == "fronts_fabric") or k in ("things_marble", "things_signs_metal"): continue        # curb lines and sign plates are smaller than this mesh can see
        for p in pieces(v):
            s = np.sort(np.ptp(p.reshape(-1, 3), axis=0))
            if s[1] < MIN: left += 1; continue
            kept += 1; loose |= shell(p)
    print("street objects kept", kept, "left out", left); return solid | loose


if __name__ == "__main__":
    s = wrap(); s[:, :, :4] = s[:, :, 4:5]                                       # carry walls down through the ground
    m = surface(s); m.export(BUILD / "stl/street.stl"); print("street, solid above ground", round(s[:, :, 4:].sum() * D ** 3), "m3,", len(m.faces), "triangles, closed", m.is_watertight, m.bounds.round(1).tolist())
    np.savez_compressed(BUILD / "solid.npz", street=s)
    ring = []
    for r in buildings():                                                          # the blocks around, down to 1 m below ground
        q = Polygon(r["ring"], r["holes"]).buffer(0).simplify(.2); c = q.centroid
        if r["elm"] or not (-185 < c.x < 145 and -150 < c.y < 150): continue
        for p in getattr(q, "geoms", [q]):
            if p.area < 20 or r["top"] < 2.5: continue
            m = trimesh.creation.extrude_polygon(p, r["top"] + 1, engine="earcut"); m.apply_translation([0, 0, -1]); ring.append(m)
    trimesh.util.concatenate(ring).export(BUILD / "stl/ring.stl"); print("blocks around", len(ring))
    b = trimesh.creation.box(bounds=np.array([BUS["x"], BUS["y"], BUS["z"]]).T); b.export(BUILD / "stl/bus.stl")
