"""The test. Every robot makes the same deliveries on the half of Elm Street it did not learn on, in MuJoCo, until it arrives or fails.

Decided before any result was seen:
  arrived   its centre is within 0.5 m of the door
  hit       the body touches anything that isn't the ground. The delivery ends there
  stuck     it has not moved 0.5 m in 15 seconds
  tipped    it leans more than 45 degrees
  late      1 minute plus twice the time the route takes at 1 m/s, or it wandered 3 m out of its half
Run: python src/drive.py street_west_1     drives the robot that learned on the east half, seed 1, on the west half
     python src/test_all.py 4              everything"""
import os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
from functools import lru_cache
import numpy as np, mujoco
import world as W, env as E, robot as B
OTHER = dict(west="east", east="west"); ENDS = ("arrived", "hit", "stuck", "tipped", "late")


@lru_cache
def test_world(rough=0., ground=True, things=True, grip=None, made=None):
    """The real street as the physics engine and as the sensors see it. rough: bumps, in metres. ground=False: no curbs. things=False: no objects.
    made: a practice world instead, as (kind, half, layout)."""
    H, obj, wall = W.real(); H = H if ground else np.zeros_like(H); occ = obj | wall if things else wall
    if made: H, D = W.make(*made); occ = D <= 0
    F = H
    if rough:
        n = np.random.default_rng(5).standard_normal(H.shape); from scipy import ndimage as nd
        n = nd.gaussian_filter(n, 3); F = H + n / n.std() * rough                                  # bumps about 0.4 m across
    top = W.row(-11.5); boxes = [(a, b + top * W.R, c, d) for a, b, c, d in W.rectangles(occ[top:W.row(11.5)])]
    m = B.build(F[::-1], [(a, -b, c, d) for a, b, c, d in boxes], (W.X0 + W.X1) / 2, 0.)
    if grip: m.geom_friction[m.geom_friction[:, 0] == B.FRICTION, 0] = grip
    return m, np.round(F * 1000).astype("i2"), np.round(W.distance(occ) * 100).astype("u1")


class Net:
    def __init__(self, f): q = np.load(f); self.l = [(q[f"w{i}"], q[f"b{i}"]) for i in range(3)]
    def __call__(self, o, run=None):
        for i, (w, b) in enumerate(self.l): o = w @ o + b; o = np.tanh(o) if i < 2 else o
        return np.clip(o, -1, 1)


# 100 deliveries take about 4 minutes on one free core
def deliver(act, q, noise=1., bumps=False, **street):
    """One delivery. act(what the robot senses, run) gives speed and turn from -1 to 1. bumps: touching things doesn't end the delivery. Returns how it ended and the path, 5 points a second."""
    m, H, D = test_world(**street); d = mujoco.MjData(m); xc = (W.X0 + W.X1) / 2; route = q["route"].astype(float); n = len(route); x, z = q["a"]; th = q["heading"]; lo, hi = W.HALVES[q["half"]]
    seed(q["seed"]); d.qpos[:3] = x - xc, -z, H[W.row(z), W.col(x)] * .001 + .02; d.qpos[3], d.qpos[6] = np.cos(-th / 2), np.sin(-th / 2); mujoco.mj_forward(m, d)
    seg, t, left = E.advance(route, n, 0, 0., x, z); o = np.zeros(E.OBS, "f4"); av = aw = v = w = 0.; path = []; anchor, since = np.array([x, z]), 0; limit = int((60 + 2 * q["length"]) / E.DT); end = "late"; tv = tw = 0.; sub = round(E.DT / B.STEP); robot = m.body("robot").id; run = {"q": q}
    for k in range(limit):
        E.sense(H, D, x, z, th, v, w, av, aw, route, n, seg, t, left, False, noise, o); run.update(x=x, z=z, th=th, v=v); a = act(o, run); av, aw = float(a[0]), float(a[1]); gv, gw = E.VMIN + (av + 1) / 2 * (E.VMAX - E.VMIN), aw * E.WMAX; hit = False; x0, z0 = x, z
        path.append((x, z, d.qpos[2], *d.qpos[3:7]))
        for i in range(sub):                                           # the same speed and turning limits as the light simulator
            tv += np.clip(gv - tv, -2 * E.ACC * B.STEP, E.ACC * B.STEP); tw += np.clip(gw - tw, -E.WACC * B.STEP, E.WACC * B.STEP); B.drive(d, tv, -tw); mujoco.mj_step(m, d)
            if i % 5 == 4 and touching(m, d):
                hit = True
                if not bumps: break
        px, py, yaw, up = B.pose(d); x, z, th = px + xc, -py, -yaw; v = d.qvel[0] * np.cos(yaw) + d.qvel[1] * np.sin(yaw); w = -d.qvel[5]; seg, t, left = E.advance(route, n, seg, t, x, z)
        if np.hypot(x - anchor[0], z - anchor[1]) > .5: anchor = np.array([x, z]); since = 0
        else: since += 1
        if np.hypot(*(route[-1] - (x, z))) < E.GOAL: end = "arrived"
        elif hit and not bumps: end = "hit"
        elif up < np.cos(np.pi / 4): end = "tipped"
        elif since * E.DT >= 15: end = "stuck"
        elif x < lo - 3 or x > hi + 3: end = "late"
        else: continue
        break
    path.append((x, z, d.qpos[2], *d.qpos[3:7])); return end, np.array(path, "f4")


from numba import njit
@njit(cache=True)
def seed(s): np.random.seed(s % (1 << 31))


def touching(m, d):
    c = d.contact; g = c.geom[:d.ncon]; return bool(len(g)) and bool(((m.geom_contype[g] == 2).any(1)).any())


RAMPS = {-85.56: -83.9, -26.06: -24.6, -9.75: -8.4}                    # where the ramps are, for each crosswalk on the map


def test(act, half, name, n=100, lined_up=False, flat=False, **k):
    """The first n deliveries on one half. lined_up: the directions lead straight to the ramps. flat: in the flat world with boxes instead, in 10 layouts nobody practiced in."""
    t = time.time(); Q = W.deliveries(half)[:n]
    if lined_up: W.CROSSINGS = {h: tuple(RAMPS.get(c, c) for c in v) for h, v in W.CROSSINGS.items()}; Q = [dict(q, route=W.best_route(q["a"], q["b"], half)) for q in Q]
    r = [deliver(act, q, **k, **(dict(made=("boxes", half, 100 + i % 10)) if flat else {})) for i, q in enumerate(Q)]; out = W.ROOT / "build/runs"; out.mkdir(exist_ok=True)
    np.savez_compressed(out / f"{name}.npz", end=np.array([e for e, _ in r]), n=np.array([len(p) for _, p in r]), path=np.concatenate([p for _, p in r])); print(name, {e: sum(a == e for a, _ in r) for e in ENDS}, f"{time.time() - t:.0f} s", flush=True)


VARIANTS = dict(flat=dict(flat=True), no_curbs=dict(ground=False), no_objects=dict(things=False), lined_up=dict(lined_up=True, n=50), bumps=dict(bumps=True, n=50), wet=dict(grip=.5, n=50), rough=dict(rough=.012, n=50))
def main(job):
    """<world>_<half>_<seed>[@variant]. The half is the one it is tested on. The policy is the one that learned on the other."""
    name, _, variant = job.partition("@"); mode, half, s = name.rsplit("_", 2)
    if mode.startswith("planner"): from planner import Planner; act = Planner(mode.split("-")[1])
    else: act = Net(W.ROOT / f"build/policies/{mode}_{OTHER[half]}_{s}.npz")
    test(act, half, job, **(VARIANTS[variant] if variant else {}))
if __name__ == "__main__":
    for job in sys.argv[1:]: main(job)
