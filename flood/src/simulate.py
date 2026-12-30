"""Rain on Davis Square, with ANUGA's full shallow water equations. Same mesh, same rain, same walls. Only the ground changes.

  python src/simulate.py                 every run in RUNS that isn't done yet
  python src/simulate.py scan map10      just these
Each run writes build/runs/<name>.npz: depth on every triangle once a minute, the deepest it got, and where the water went."""
import json, os, sys, time
THREADS = int(os.environ.setdefault("OMP_NUM_THREADS", "1"))
import numpy as np, shapely, anuga
from anuga.operators.rate_operators import Rate_operator
from scipy.ndimage import map_coordinates
from ground import BUILD, CELL, DATA, HALF, OUTER_R, buildings
RUNS = {  # name: anything that differs from the main setup. Runs that only need the deepest water stop at 45 minutes, once the worst has passed
    "scan": dict(minutes=70), "map10": dict(minutes=70), "map1": dict(minutes=70),
    # how much is noise: half the scan's points, the other half, gaps filled another way, a finer mesh
    "halfA": {}, "halfB": {}, "scanfill": {}, "scan fine": dict(ground="scan", area=.1, minutes=35), "map10 fine": dict(ground="map10", area=.1, minutes=35),
    # what causes the gap
    "scan1": {}, "scan10": {}, "map10fine": {}, "map10all": {},
    # a bigger storm, and the settings that had to be made up
    **{f"{g} 100-year": dict(ground=g, years=100) for g in ("scan", "map10", "map1")},
    **{f"{g} {k}": dict(ground=g, **v) for k, v in {"rough": dict(n=.03), "drains": dict(allow=18.), "basins": dict(basins=True), "alone": dict(alone=True)}.items() for g in ("scan", "map10")},
}
AREA, MANNING, MINUTES, STEP = .2, .013, 45, 20      # largest triangle near the square in m2 (about 60 cm a side), roughness, length, seconds between looks


def storm(years):
    """NOAA Atlas 14 depths for Somerville, nested: the worst 5 minutes in the middle of the worst 10, and so on. mm per hour in 5 minute steps, one hour."""
    q = json.loads((DATA / "atlas14.json").read_text())["inches"][str(years)]; t = [5, 10, 15, 30, 60]; d = np.interp(np.arange(0, 61, 5), [0] + t, [0] + [q[str(k)] * 25.4 for k in t]); step = np.diff(d); out = np.zeros(12)
    for i, v in enumerate(step): out[5 + (i + 1) // 2 * (1 if i % 2 else -1)] = v
    return out * 12


def ring(p): c = np.array(shapely.geometry.polygon.orient(p).exterior.coords)[:-1]; return c.tolist()
def make(area, alone):
    outer = shapely.Point(0, 0).buffer(58 if alone else OUTER_R, quad_segs=16); walls = shapely.make_valid(buildings().buffer(.15, join_style="mitre").buffer(-.15, join_style="mitre")).simplify(.25); land = outer.difference(walls.buffer(0))
    land = max(getattr(land, "geoms", [land]), key=lambda g: g.area).buffer(-.05).buffer(.05, join_style="mitre").simplify(.1)             # the open ground you can reach from the square
    land = max(getattr(land, "geoms", [land]), key=lambda g: g.area); edge = ring(shapely.Polygon(land.exterior)); holes = [ring(shapely.Polygon(h)) for h in land.interiors if shapely.Polygon(h).area > 2]
    tags = dict(open=[], wall=[]); R = 58 if alone else OUTER_R
    for i, a in enumerate(edge): b = edge[(i + 1) % len(edge)]; tags["open" if np.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) > R - 1.5 else "wall"].append(i)
    size = lambda x, y: np.where(np.hypot(x, y) < 53, area, np.clip(area + (np.hypot(x, y) - 53) * .25, area, 3.))
    return edge, holes, tags, size


def mesh(area, alone):
    f = BUILD / f"mesh-{area}{'-alone' if alone else ''}.msh"; edge, holes, tags, size = make(area, alone)
    if not f.exists(): anuga.create_mesh_from_regions(edge, tags, maximum_triangle_area=3., interior_holes=holes, hole_tags=[dict(wall=list(range(len(h)))) for h in holes], size_field=size, relax_passes=4, minimum_triangle_angle=28, filename=str(f), fail_if_polygons_outside=False, verbose=False, poly_geo_reference=anuga.Geo_reference(), mesh_geo_reference=anuga.Geo_reference())
    d = anuga.Domain(str(f)); assert abs(d.get_centroid_coordinates(absolute=True) - d.get_centroid_coordinates()).max() == 0; return d      # 0,0 stays in the middle of the square


def run(name, ground=None, years=10, area=AREA, n=MANNING, allow=0., basins=False, alone=False, minutes=None):
    out = BUILD / "runs" / f"{name}.npz"; out.parent.mkdir(exist_ok=True)
    if out.exists(): return
    print('start', name, flush=True)
    d = mesh(area, alone); d.set_omp_num_threads(THREADS); d.set_name("run"); d.set_datadir(str(BUILD)); d.set_store(False); d.set_flow_algorithm("DE0"); z = np.load(BUILD / "ground.npz")[ground or name].astype(float)
    d.set_quantity("elevation", lambda x, y: map_coordinates(z, [(np.asarray(y) + HALF) / CELL - .5, (np.asarray(x) + HALF) / CELL - .5], order=1, mode="nearest")); d.set_quantity("friction", n); d.set_quantity("stage", expression="elevation")
    d.set_boundary({k: (anuga.Reflective_boundary(d) if k != "open" else anuga.Dirichlet_boundary([-6., 0, 0])) for k in d.get_boundary_tags()})     # water falls off the outer edge
    mmh = storm(years); fall = lambda t: max(0., mmh[int(t // 300)] - allow) / 3.6e6 if t < 3600 else 0.
    Rate_operator(d, rate=fall)
    if basins:   # a made-up catch basin every 30 m along the city's curb lines, the same places in every version, each taking up to 1 cubic foot a second
        from curbs import inlets
        g = d.get_centroid_coordinates()
        for p in inlets():
            r = np.hypot(*(g - p).T); at = np.nonzero(r < max(.5, r.min() + 1e-6))[0]
            if r.min() < 1.5: Rate_operator(d, rate=-.0283 / d.areas[at].sum(), indices=at)
    c = d.get_centroid_coordinates(); a = d.areas; bed = d.quantities["elevation"].centroid_values; w = d.quantities["stage"].centroid_values; top = np.zeros(len(a)); frames = [np.zeros(len(a), "f2")]; rain = 0.; wrong = []; t0 = time.time()
    for t in d.evolve(yieldstep=STEP, finaltime=(minutes or MINUTES) * 60):
        h = np.maximum(w - bed, 0); top = np.maximum(top, h)
        if t and t % 60 == 0: frames.append(h.astype("f2"))
        if t % 300 == 0: print(name, int(t // 60), "min", round(time.time() - t0), "s", flush=True)
        if t == 0: continue
        rain += fall(t - 1) * STEP * a.sum(); left = -d.get_boundary_flux_integral() if hasattr(d, "get_boundary_flux_integral") else np.nan; wrong.append((t, rain, float((h * a).sum()), left))
    m = np.array(wrong); err = (m[-1, 1] - m[-1, 2] - m[-1, 3]) / m[-1, 1] * 100
    np.savez_compressed(out, xy=c.astype("f4"), area=a.astype("f4"), bed=bed.astype("f4"), top=top.astype("f4"), frames=np.array(frames), balance=m, vertices=d.get_vertex_coordinates().astype("f4") if name == "scan" else 0)
    print(f"{name}: {len(a)} triangles, {time.time() - t0:.0f} s, rain {m[-1, 1]:.1f} m3, on the ground {m[-1, 2]:.1f}, left {m[-1, 3]:.1f}, unaccounted {err:.4f}%, deepest {top.max():.2f} m", flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:] or RUNS: run(k, **RUNS[k])
