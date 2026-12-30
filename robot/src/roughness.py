"""How bumpy is real ground? From the open street LiDAR of Davis Square, the next stretch of Elm Street. The model's sidewalks are perfectly flat,
so one test adds bumps of this size. A scanner's own noise is in here too, so this is an upper limit. Run: python src/roughness.py"""
import numpy as np
from scipy import ndimage as nd
import world as W
s = W.S.scan(); g = np.isin(s["kind"], (2, 12)); x, z, h = s["x"][g], s["z"][g], s["h"][g]; R = .2
i, j = ((x - 48) / R).astype(int), ((z + 60) / R).astype(int); n = (720, 760); ok = (i >= 0) & (i < n[0]) & (j >= 0) & (j < n[1]); c, t = np.zeros(n), np.zeros(n); np.add.at(c, (i[ok], j[ok]), 1); np.add.at(t, (i[ok], j[ok]), h[ok])
m = np.where(c >= 3, t / np.maximum(c, 1), np.nan); out = []
for a in range(0, n[0] - 10, 10):
    for b in range(0, n[1] - 10, 10):                                  # 2 m tiles: what is left after taking out the slope
        q = m[a:a + 10, b:b + 10]; k = ~np.isnan(q)
        if k.sum() < 80: continue
        u, v = np.nonzero(k); M = np.c_[u, v, np.ones(len(u))]; r = q[k] - M @ np.linalg.lstsq(M, q[k], rcond=None)[0]
        if np.ptp(r) < .08: out.append(r.std())                        # leave out tiles with a curb in them
print(f"{len(out)} tiles of 2 m. Bumps, root mean square: median {np.median(out) * 1000:.1f} mm, 90th percentile {np.percentile(out, 90) * 1000:.1f} mm")
