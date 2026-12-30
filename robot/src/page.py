"""What the page loads: every delivery as driven in MuJoCo, the policies for the live robot, the walking map and the flat test worlds.
Run: python src/page.py [flat seed] [curbs seed]. Without seeds it takes, for each kind of robot, the one closest to its average."""
# flat: the flat-world robot in the flat world. plain: the same robot on Elm Street. street: the robot that learned with real curbs
import json, sys
import numpy as np
import world as W, env as E, drive as V

RUNS, POL, OUT = W.ROOT / "build/runs", W.ROOT / "build/policies", W.ROOT / "results"
arrived = lambda m, s: sum((np.load(RUNS / f"{m}_{h}_{s}.npz")["end"] == "arrived").sum() for h in W.HALVES)
def typical(m): a = {s: arrived(m, s) for s in range(1, 9) if all((RUNS / f"{m}_{h}_{s}.npz").exists() for h in W.HALVES)}; mean = np.mean(list(a.values())); return min(a, key=lambda s: (abs(a[s] - mean), s))


def euler(q):
    """yaw, pitch and roll from MuJoCo's quaternion, in the page's axes."""
    w, x, y, z = q.T; return np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)), np.arcsin(np.clip(2 * (w * y - z * x), -1, 1)), np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))


def pack(path, stride=2):
    """x, z, height in cm and turn, pitch, roll in 1/10000 rad, as 16-bit whole numbers. Every second point, and always the last."""
    p = path[np.unique(np.r_[np.arange(0, len(path), stride), len(path) - 1])]; a, b, c = euler(p[:, 3:7]) if p.shape[1] > 6 else (-p[:, 3], np.zeros(len(p)), np.zeros(len(p))); return np.c_[p[:, 0] * 100, p[:, 1] * 100, p[:, 2] * 100, a * 1e4, b * 1e4, c * 1e4].round().astype("<i2")


ROBOT = dict(plain="boxes", street="curbs"); LAYOUTS = 10


def average():
    """The numbers painted on the page: arrivals out of 100, average of every robot trained. From results/."""
    import csv; T = {r["learned_in"]: r for r in csv.DictReader(open(OUT / "comparisons.csv"))}; V_ = {(r["test"], r["learned_in"]): r for r in csv.DictReader(open(OUT / "variants.csv"))}
    return dict(flat=round(float(V_["flat", "boxes"]["arrived_per_100"])), plain=round(float(T["boxes"]["arrived_per_100"])), street=round(float(T[ROBOT["street"]]["arrived_per_100"])))


def main(seeds):
    blobs, at, runs, qs = [], 0, [], []
    for h in W.HALVES:
        for i, q in enumerate(W.deliveries(h)): qs.append(dict(half=h, a=q["a"], b=q["b"], across=q["across"], length=q["length"], route=np.round(q["route"], 1).tolist()))
    def add(p):
        nonlocal at; b = pack(p); blobs.append(b); at += len(b); return [at - len(b), len(b)]
    for who, m, v in (("flat", "boxes", "@flat"), ("plain", "boxes", ""), ("street", ROBOT["street"], "")):
        k = 0
        for h in W.HALVES:
            f = np.load(RUNS / f"{m}_{h}_{seeds['plain' if who == 'flat' else who]}{v}.npz"); e = np.r_[0, np.cumsum(f["n"])]
            for i, end in enumerate(f["end"]): runs.append([who, k, str(end), *add(f["path"][e[i]:e[i + 1]])]); k += 1
    boxes = [[[round(float(v), 2) for v in b] for h in W.HALVES for b in W.rectangles((W.make("boxes", h, 100 + k)[1] <= 0) & ~(W.outlines() | (abs(W.Z) > 11.5)) & ((W.X < W.SPLIT) == (h == "west")))] for k in range(LAYOUTS)]
    paths = np.concatenate(blobs); (OUT / "paths.bin").write_bytes(paths.tobytes()); nets, w, at = {}, [], 0
    for who, m in ROBOT.items():
        for h in W.HALVES:                                             # named by the half it learned on
            f = np.load(POL / f"{m}_{h}_{seeds[who]}.npz"); L = []
            for i in range(3):
                for a in (f[f"w{i}"], f[f"b{i}"]): k = float(abs(a).max() / 32767); w.append((a / k).round().astype("<i2").ravel()); L.append([at, *a.shape, k]); at += a.size
            nets[f"{who}_{h}"] = L
    (OUT / "policies.bin").write_bytes(np.concatenate(w).tobytes())
    count = {who: {e: sum(r[0] == who and r[2] == e for r in runs) for e in V.ENDS} for who in ("flat", "plain", "street")}
    (OUT / "page.json").write_text(json.dumps(dict(units="metres, seconds. paths.bin: x, z, height in cm, turn, pitch, roll in 1/10000 rad, 0.4 s apart, 16-bit", seeds=seeds, dt=.4, split=W.SPLIT, crossings=[*W.CROSSINGS["west"], *W.CROSSINGS["east"]], middle={str(s): [round(W.mid(a, s), 2) for a in range(-90, 47)] for s in (-1, 1)},
        deliveries=qs, runs=runs, count=count, average=average(), boxes=boxes, **json.load(open(W.ROOT / "src/film.json")), nets=nets), separators=(",", ":"))); print({f.name: f"{f.stat().st_size / 1e6:.2f} MB" for f in OUT.iterdir()}, seeds, count)


if __name__ == "__main__": a = sys.argv[1:]; main(dict(plain=int(a[0]), street=int(a[1])) if a else dict(plain=typical("boxes"), street=typical(ROBOT["street"])))
