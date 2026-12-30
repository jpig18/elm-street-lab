"""The light simulator the policies learn in, and the sensors. Many robots at once, compiled with numba.

The robot moves as told, limited in speed and acceleration. It stops at a step up it can't climb and drives off steps down, as the MuJoCo
robot does (src/robot.py). Learning happens here because it is about 100 times faster. Every reported result is driven in MuJoCo instead.

What the robot senses, 92 numbers, the same in every world:
  36 distances to the nearest thing, all around, up to 6 m     a flat laser scan
  45 ground heights ahead, 0.5 to 2.4 m out                    a depth camera looking down
  where the route goes next, how far is left, its own speed and its last command"""
import numpy as np
from numba import njit, prange
import world as W

RAYS, REACH, RINGS, SPOKES = 36, 6., np.array([.5, .8, 1.2, 1.7, 2.4]), np.radians(np.arange(-90, 91, 22.5))
OBS = RAYS + 45 + 11
VMAX, VMIN, WMAX, ACC, WACC, DT, SUB = 1.5, -.5, 1.5, 1.5, 6., .2, 4
GOAL, LEAD = .5, 3.                                                    # arrived within 0.5 m (as in Vid2Sim). The route point to aim for is 3 m ahead
R, X0, Z0 = W.R, W.X0, W.Z0
WX, WZ = np.array([-.25, 0, .25, -.25, 0, .25]), np.array([-.29, -.29, -.29, .29, .29, .29])


@njit(cache=True, fastmath=True)
def look(G, x, z):
    u = min(max((x - X0) / R - .5, 0.), G.shape[1] - 1.001); v = min(max((z - Z0) / R - .5, 0.), G.shape[0] - 1.001); i, j = int(u), int(v); a, b = u - i, v - j
    return (G[j, i] * (1 - a) + G[j, i + 1] * a) * (1 - b) + (G[j + 1, i] * (1 - a) + G[j + 1, i + 1] * a) * b


@njit(cache=True, fastmath=True)
def sense(H, D, x, z, th, v, w, av, aw, route, n, seg, t, left, mirror, noise, o):
    """Angles run from +x towards +z. The aim point is on route piece seg, at fraction t."""
    m = -1. if mirror else 1.
    for k in range(RAYS):
        a = th + m * 2 * np.pi * k / RAYS; c, s = np.cos(a), np.sin(a); d = 0.
        for _ in range(40):
            f = look(D, x + c * d, z + s * d) * .01
            if f < .03: break
            d += max(f - .02, .02)
            if d >= REACH: d = REACH; break
        o[k] = min(max(d + noise * .02 * np.random.randn(), 0.), REACH) / REACH
    h0 = look(H, x, z) * .001; q = RAYS
    for r in RINGS:
        for p in SPOKES: a = th + m * p; o[q] = min(max((look(H, x + np.cos(a) * r, z + np.sin(a) * r) * .001 - h0 + noise * .01 * np.random.randn()) * 5, -1.5), 1.5); q += 1
    for back in range(2):                                              # the aim point, and the route 3 m past it
        i, u, go = seg, t, 3. * back
        while go > 0 and i < n - 1:
            L = np.hypot(route[i + 1, 0] - route[i, 0], route[i + 1, 1] - route[i, 1]); r = (1 - u) * L
            if r > go or i == n - 2: u = min(1., u + go / max(L, 1e-6)); go = 0.
            else: go -= r; i += 1; u = 0.
        px = route[i, 0] + (route[i + 1, 0] - route[i, 0]) * u - x; pz = route[i, 1] + (route[i + 1, 1] - route[i, 1]) * u - z; d = np.hypot(px, pz); a = np.arctan2(pz, px) - th
        o[q] = min(d, 8.) / 4; o[q + 1] = np.cos(a); o[q + 2] = m * np.sin(a); q += 3
    o[q] = min(left, 10.) / 5; o[q + 1] = v / VMAX; o[q + 2] = m * w / WMAX; o[q + 3] = av; o[q + 4] = m * aw


@njit(cache=True, fastmath=True)
def advance(route, n, seg, t, x, z):
    """Slide the aim point along the route while the robot is within 3 m of it. Returns piece, fraction and route left after it."""
    while True:
        px = route[seg, 0] + (route[seg + 1, 0] - route[seg, 0]) * t; pz = route[seg, 1] + (route[seg + 1, 1] - route[seg, 1]) * t
        if np.hypot(px - x, pz - z) > LEAD or (seg == n - 2 and t >= 1): break
        t += .1 / max(np.hypot(route[seg + 1, 0] - route[seg, 0], route[seg + 1, 1] - route[seg, 1]), .05)
        if t >= 1:
            if seg < n - 2: seg += 1; t = 0.
            else: t = 1.
    left = (1 - t) * np.hypot(route[seg + 1, 0] - route[seg, 0], route[seg + 1, 1] - route[seg, 1])
    for i in range(seg + 1, n - 1): left += np.hypot(route[i + 1, 0] - route[i, 0], route[i + 1, 1] - route[i, 1])
    return seg, t, left


@njit(cache=True, fastmath=True)
def hits(D, x, z, th):
    c, s = np.cos(th), np.sin(th)
    if look(D, x + .04 * c, z + .04 * s) < 33.5 or look(D, x - .04 * c, z - .04 * s) < 33.5: return True
    for a in (-.37, .37):
        for b in (-.335, .335):
            if look(D, x + a * c - b * s, z + a * s + b * c) < 2: return True
    return False


@njit(cache=True, fastmath=True)
def move(H, D, x, z, th, v, w, tv, tw, climb):
    """0.2 s of driving. Returns the new state and whether it hit something."""
    dt = DT / SUB
    for _ in range(SUB):
        v += min(max(tv - v, -ACC * dt * 2), ACC * dt); w += min(max(tw - w, -WACC * dt), WACC * dt); th2 = th + w * dt; nx = x + np.cos(th) * v * dt; nz = z + np.sin(th) * v * dt; c, s = np.cos(th), np.sin(th); c2, s2 = np.cos(th2), np.sin(th2); stop = False
        for k in range(6):                                             # would any wheel have to climb a step that is too high?
            ax, az = x + WX[k] * c - WZ[k] * s, z + WX[k] * s + WZ[k] * c; bx, bz = nx + WX[k] * c2 - WZ[k] * s2, nz + WX[k] * s2 + WZ[k] * c2; L = np.hypot(bx - ax, bz - az)
            if L > 1e-5 and look(H, ax + (bx - ax) / L * .14, az + (bz - az) / L * .14) - look(H, ax, az) > climb: stop = True; break
        if stop: v = 0.; w = 0.
        else: x, z, th = nx, nz, th2
        if hits(D, x, z, th): return x, z, th, v, w, True
    return x, z, th, v, w, False


@njit(cache=True, parallel=True, fastmath=True)
def step(Hs, Ds, st, si, act, last, routes, ns, mirror, lo, hi, obs, rew, done, why):
    """st: x z th v w t left climb | anchor x z. si: world seg steps still route limit"""
    for e in prange(len(st)):
        q, i = st[e], si[e]; H, D = Hs[i[0]], Ds[i[0]]; m = -1. if mirror[e] else 1.; av, aw = min(max(act[e, 0], -1.), 1.), m * min(max(act[e, 1], -1.), 1.); r, n = routes[i[4]], ns[i[4]]
        tv = VMIN + (av + 1) / 2 * (VMAX - VMIN); px = r[i[1], 0] + (r[i[1] + 1, 0] - r[i[1], 0]) * q[5]; pz = r[i[1], 1] + (r[i[1] + 1, 1] - r[i[1], 1]) * q[5]; before = q[6] + np.hypot(px - q[0], pz - q[1])
        q[0], q[1], q[2], q[3], q[4], hit = move(H, D, q[0], q[1], q[2], q[3], q[4], tv, aw * WMAX, q[7]); i[1], q[5], q[6] = advance(r, n, i[1], q[5], q[0], q[1])
        px = r[i[1], 0] + (r[i[1] + 1, 0] - r[i[1], 0]) * q[5]; pz = r[i[1], 1] + (r[i[1] + 1, 1] - r[i[1], 1]) * q[5]; after = q[6] + np.hypot(px - q[0], pz - q[1]); i[2] += 1
        if np.hypot(q[0] - q[8], q[1] - q[9]) > .5: q[8], q[9] = q[0], q[1]; i[3] = 0
        else: i[3] += 1
        end = np.hypot(r[n - 1, 0] - q[0], r[n - 1, 1] - q[1]) < GOAL and q[6] < 3.; why[e] = 1 if end else 2 if hit else 3 if i[3] * DT >= 15 else 4 if i[2] >= i[5] or q[0] < lo - 3 or q[0] > hi + 3 else 0; done[e] = why[e] > 0
        rew[e] = before - after - .05 * (abs(aw - last[e, 1]) + .5 * abs(av - last[e, 0])) - .02 + (10. if why[e] == 1 else -10. if why[e] else 0.); last[e, 0], last[e, 1] = av, aw
        sense(H, D, q[0], q[1], q[2], q[3], q[4], av, aw, r, n, i[1], q[5], q[6], mirror[e], 1., obs[e])


class Street:
    """Robots on random errands in one half of the street, spread over many versions of one kind of world."""
    def __init__(self, mode, half, n=512, seed=0, layouts=32, routes=2000):
        self.n, self.rng = n, np.random.default_rng(seed); self.lo, self.hi = W.HALVES[half]; made = [W.make(mode, half, k) for k in range(layouts if mode != "empty" else 1)]
        self.H = np.stack([np.round(h * 1000).astype("i2") for h, _ in made]); self.D = np.stack([np.round(d * 100).astype("u1") for _, d in made]); d = W.doors(half); rs = []
        while len(rs) < routes:
            a, b = (d[i] for i in self.rng.choice(len(d), 2, replace=False)); shift, off = self.rng.uniform(-1.5, 1.5), self.rng.uniform(-.5, .5); p = W.best_route(a, b, half, shift, off)
            if W.length(p) >= 5: rs.append(p)
        self.ns = np.array([len(p) for p in rs]); self.routes = np.zeros((len(rs), self.ns.max(), 2)); self.long = np.array([W.length(p) for p in rs])
        for i, p in enumerate(rs): self.routes[i, :len(p)] = p
        self.st, self.si, self.last, self.mirror = np.zeros((n, 10)), np.zeros((n, 6), int), np.zeros((n, 2)), np.zeros(n, bool); self.obs, self.rew, self.done, self.why = np.zeros((n, OBS), "f4"), np.zeros(n, "f4"), np.zeros(n, bool), np.zeros(n, int); self.reset(np.arange(n))
    def reset(self, ids):
        for e in ids:
            while True:                                                # a random errand, picked up at a random point along the way
                k, w = self.rng.integers(len(self.ns)), self.rng.integers(len(self.H)); r = self.routes[k, :self.ns[k]]; i = 0 if self.rng.random() < .5 else self.rng.integers(len(r) - 1); u = 0. if i == 0 else self.rng.random(); p = r[i] + (r[i + 1] - r[i]) * u + self.rng.uniform(-.4, .4, 2); th = self.rng.uniform(-np.pi, np.pi)
                if not hits(self.D[w], p[0], p[1], th): break
            s, t, left = advance(self.routes[k], self.ns[k], i, u, p[0], p[1]); self.st[e] = p[0], p[1], th, 0, 0, t, left, 1000 * self.rng.uniform(.09, .13), p[0], p[1]; self.si[e] = w, s, 0, 0, k, int((60 + 2 * self.long[k]) / DT); self.last[e] = 0; self.mirror[e] = self.rng.random() < .5
            sense(self.H[w], self.D[w], p[0], p[1], th, 0, 0, 0, 0, self.routes[k], self.ns[k], s, t, left, self.mirror[e], 1., self.obs[e])
    def step(self, act):
        step(self.H, self.D, self.st, self.si, act.astype("f8"), self.last, self.routes, self.ns, self.mirror, self.lo, self.hi, self.obs, self.rew, self.done, self.why); return self.obs, self.rew, self.done, self.why


if __name__ == "__main__":
    import time
    t = time.time(); s = Street("street", "west", 512); print("build", time.time() - t); a = np.random.default_rng(0).uniform(-1, 1, (512, 2)); s.step(a); t = time.time(); c = np.zeros(5, int)
    for _ in range(500): _, _, d, w = s.step(a); c += np.bincount(w, minlength=5); s.reset(np.flatnonzero(d))
    print(f"{500 * 512 / (time.time() - t):.0f} steps/s", c, s.D.nbytes / 1e6, "MB", np.abs(s.obs).max())
