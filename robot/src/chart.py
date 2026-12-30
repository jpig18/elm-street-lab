"""The picture of the result: every test drive of both robots on the map, and where each kind gives up. Run: python src/chart.py"""
import csv, json
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import world as W, report as R, page as P
bold = W.ROOT / "build/InterBold.ttf"; f = instantiateVariableFont(TTFont(W.ROOT.parent / ".cache/fonts/Inter.ttf"), {"wght": 640, "opsz": 28}); [f["name"].setName("Inter Bold X", i, 3, 1, 1033) for i in (1, 4, 16)]; f.save(bold); BOLD = fm.FontProperties(fname=bold)
fm.fontManager.addfont(W.ROOT.parent / ".cache/fonts/Inter.ttf"); plt.rcParams.update({"font.family": "Inter", "text.color": "#111", "axes.edgecolor": "none"})
ORANGE, BLUE, GRAY = "#f0540f", "#1769ff", "#66686c"; T = {r["learned_in"]: r for r in csv.DictReader(open(W.ROOT / "results/comparisons.csv"))}
V_ = {(r["test"], r["learned_in"]): r for r in csv.DictReader(open(W.ROOT / "results/variants.csv"))}
F, A, B = round(float(V_["flat", "boxes"]["arrived_per_100"])), *(round(float(T[k]["arrived_per_100"])) for k in ("boxes", "curbs")); H, OBJ, WALL = W.real(); BLD = json.load(open(W.ROOT.parent / "common/data/buildings.json"))


def street(ax):
    """The street from above: buildings, sidewalks and the things on them."""
    pic = np.ones((*H.shape, 3)); pic[:] = np.array([.955, .955, .945]); pic[H < -.035] = np.array([.885, .885, .88]); pic[WALL] = np.array([.80, .80, .79]); pic[OBJ & ~WALL] = np.array([.45, .46, .47])
    ax.imshow(pic, extent=(W.X0, W.X1, W.Z1, W.Z0), interpolation="antialiased"); ax.set_xlim(-88.5, 44.5); ax.set_ylim(9.6, -9.6); ax.set_aspect("equal"); ax.axis("off")


fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor="white"); fig.text(.045, .932, f"{F} of 100 in its own flat world. {A} on a real street.", fontproperties=BOLD, size=39); fig.text(.045, .886, f"The same {2 * R.N} deliveries, always on the half of the street the robot never saw. A cross is where it hit something or got stuck.", fontsize=20, color=GRAY)
for y, mode, color, name, what in ((.595, "boxes", ORANGE, "Learned in a flat world", f"Flat ground, random boxes. There it makes {F} of 100."), (.31, "curbs", BLUE, "Learned with real curbs", "The same boxes, on the real ground of Elm Street.")):
    ax = fig.add_axes((.045, y, .91, .234)); street(ax); r = R.load(mode, P.typical(mode)); ok = r["end"] == "arrived"
    for p in r["paths"]: ax.plot(p[:, 0], p[:, 1], color=color, lw=.9, alpha=.22)
    ax.plot(*r["last"][~ok].T, "x", color="#111", ms=9, mew=2.2); fig.text(.045, y + .243, name, fontproperties=BOLD, size=23, color=color); fig.text(.955, y + .244, f"{what}   On Elm Street, {A if mode == 'boxes' else B} of 100", fontsize=18, color=GRAY, ha="right")
ax = fig.add_axes((.045, .085, .91, .165)); bins = np.arange(-88, 45, 4.); wide = 1.55
for k, (mode, color) in enumerate((("boxes", ORANGE), ("curbs", BLUE))):
    S = R.seeds(mode); n = np.mean([np.histogram(q["last"][q["end"] != "arrived"][:, 0], bins)[0] for q in (R.load(mode, s) for s in S)], 0) * 50 / R.N; ax.bar(bins[:-1] + 1.2 + k * wide, n, wide, color=color)
ax.set_xlim(-88.5, 44.5); ax.spines[:].set_visible(False); ax.axhline(0, color="#111", lw=1); ax.set_xticks([]); ax.tick_params(left=False, labelsize=14, labelcolor=GRAY); ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3, integer=True))
fig.text(.045, .262, "Where they fail", fontproperties=BOLD, size=23); fig.text(.955, .263, "Failed deliveries out of 100, for every 4 metres of street. Average of all robots.", fontsize=18, color=GRAY, ha="right")
fig.text(.045, .033, "A simulation in MuJoCo, not a road test. Numbers are averages of all robots trained, maps show one of them. 3D street: OpenStreet3D, built by Cyvl and contributors (CC BY 4.0).", fontsize=14.5, color=GRAY); fig.savefig(W.ROOT / "media/chart.png")
