"""A robot that doesn't learn. It finds the shortest safe path on a map (Dijkstra's algorithm) and follows it. With the full 3D street as its
map it shows how good a robot can get. With the plain map it shows what a perfect plan on the wrong map is worth."""
import heapq
from functools import lru_cache
import numpy as np
from numba import njit
from scipy import ndimage as nd
import world as W, env as E

@njit(cache=True)
def search(cost, a, b):
    h, w = cost.shape; best = np.full(h * w, np.inf); came = np.full(h * w, -1, np.int64); best[a] = 0.; q = [(0., a)]
    while q:
        d, i = heapq.heappop(q)
        if i == b: break
        if d > best[i]: continue
        r, c = i // w, i % w
        for y in (-1, 0, 1):
            for x in (-1, 0, 1):
                u, v = r + y, c + x
                if (x or y) and 0 <= u < h and 0 <= v < w and cost[u, v] < 1e6:
                    e = d + np.hypot(x, y) * cost[u, v]; j = u * w + v
                    if e < best[j]: best[j] = e; came[j] = i; heapq.heappush(q, (e, j))
    p = [b]
    while came[p[-1]] >= 0: p.append(came[p[-1]])
    return np.array(p[::-1])

@lru_cache
def cost(kind, half):
    """What it costs to drive over each 10 cm square."""
    H, obj, wall = W.real(); lo, hi = W.HALVES[half]
    if kind == "plain": H, occ = np.zeros_like(H), W.outlines() | (abs(W.Z) > 11.5)
    else: occ = obj | wall
    D = W.distance(occ); rise = nd.maximum_filter(H, 5) - nd.minimum_filter(H, 5); edge = W.distance(rise > .06) if (rise > .06).any() else np.full_like(D, 2.5)
    c = 1 + 6 * np.clip(.8 - D, 0, 1) + 4 * np.clip(.7 - edge, 0, 1); c[(D < .45) | (edge < .33)] = 1e9; c[(W.X < lo - 1) | (W.X > hi + 1)] = 1e9; return c[::2, ::2]

def nearest(c, q):
    """The closest square the robot can stand on."""
    j, i = W.row(q[1]) // 2, W.col(q[0]) // 2; y, x = np.nonzero(c[max(0, j - 12):j + 13, i - 12:i + 13] < 1e6); k = np.argmin((y - min(j, 12)) ** 2 + (x - 12) ** 2); return (max(0, j - 12) + y[k]) * c.shape[1] + i - 12 + x[k]

def path(kind, q):
    c = cost(kind, q["half"]); p = search(c, int(nearest(c, q["a"])), int(nearest(c, q["b"]))); w = c.shape[1]; P = np.stack([W.X0 + (p % w) * .1 + .05, W.Z0 + (p // w) * .1 + .05], 1)
    if len(P) < 2: return None
    return np.vstack([nd.gaussian_filter1d(P, 3, axis=0, mode="nearest"), q["b"]])

class Planner:
    """Follows its path, aiming 0.7 m ahead. Stops to turn when it faces the wrong way."""
    def __init__(self, kind): self.kind = kind; self.goal = None
    def __call__(self, o, r):
        if self.goal is not r["q"]: self.goal = r["q"]; self.p = path(self.kind, r["q"]); self.i = 0
        if self.p is None: return -2 * E.VMIN / (E.VMAX - E.VMIN) - 1, 0.
        while self.i < len(self.p) - 1 and np.hypot(*(self.p[self.i] - (r["x"], r["z"]))) < .7: self.i += 1
        dx, dz = self.p[self.i] - (r["x"], r["z"]); a = np.arctan2(dz, dx) - r["th"]; a = np.arctan2(np.sin(a), np.cos(a)); v = 1.2 * max(0., np.cos(a)) ** 3 if abs(a) < 1.2 else 0.; return (v - E.VMIN) / (E.VMAX - E.VMIN) * 2 - 1, np.clip(2.5 * a / E.WMAX, -1, 1)

if __name__ == "__main__":
    for h in W.HALVES:
        for k in ("plain", "full"): P = [path(k, q) for q in W.deliveries(h)]; print(h, k, "no path:", sum(p is None for p in P), "mean length", round(np.mean([W.length(p) for p in P if p is not None]), 1))
