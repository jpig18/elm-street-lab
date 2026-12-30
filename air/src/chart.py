"""The chart: traffic exhaust on the street in two opposite winds, and which sidewalk gets more in all sixteen. Run after report.py: python src/chart.py"""
import csv
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap as Ramp
from report import *
FONTS = sorted((ROOT.parent / ".cache/fonts").glob("Inter-*.ttf")); INK, SOFT, PLUM, PALE, BLUE = "#111111", "#666666", "#9c2c8c", "#d9d6da", "#1f6bff"
for f in FONTS: font_manager.fontManager.addfont(f)                              # used if you have it there
plt.rcParams.update({"font.family": "Inter" if FONTS else "DejaVu Sans"})
rows = {NICE.index(r["wind_from"]): r for r in csv.DictReader(open(OUT / "sides.csv")) if r["case"] == "main" and r["source"] == "lane"}
X, Z = C["x"].astype(int), C["z"].astype(int); x0, z0 = X.min(), Z.min(); ext = (x0, X.max() + 1, Z.max() + 1, z0)
def grid(v): g = np.full((Z.max() - z0 + 1, X.max() - x0 + 1), np.nan); g[Z - z0, X - x0] = v; return g
fig = plt.figure(figsize=(16, 9), dpi=120, facecolor="white"); HEAT = Ramp.from_list("h", ["#faf5fa", "#dcaed8", "#b85aac", "#8a1d7a", "#4b0a42"])
cross = [k for k in range(16) if rows[k]["upwind_over_downwind"]]; more = sum(float(rows[k]["upwind_over_downwind"]) > 1 for k in cross)
fig.text(.045, .915, "The side the wind comes from gets more of the exhaust.", size=36, weight=600, color=INK)
fig.text(.045, .866, f"Simulated traffic exhaust at nose height on Elm Street. It holds for {'all' if more == len(cross) else more} {'' if more == len(cross) else f'of '}{len(cross)} winds that blow across the street.", size=17, color=SOFT)
for i, k in enumerate((13, 5)):                                                   # west and east: nearly opposite, both nearly straight across
    c = breath(run(k), "lane"); y = .625 - i * .225; ax = fig.add_axes([.045, y, .845, .165]); ax.set_facecolor("#ededeb"); ax.imshow(grid(c / np.nanmean(c[walk])), cmap=HEAT, vmin=0, vmax=3.5, extent=ext, aspect="auto", interpolation="nearest"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    r = float(rows[k]["upwind_over_downwind"]); fig.text(.045, y + .175, f"Wind from the {NICE[k]}", size=18, weight=600, color=INK); fig.text(.89, y + .175, f"Upwind sidewalk gets {r:.1f} times as much", size=16, color=INK, ha="right")
    up = across(k) > 0; fig.patches.append(matplotlib.patches.FancyArrowPatch((.925, y + (.155 if up else .01)), (.925, y + (.01 if up else .155)), transform=fig.transFigure, color=BLUE, lw=5, arrowstyle="-|>", mutation_scale=30)); fig.text(.945, y + .078, "Wind", size=15, weight=600, color=BLUE, va="center")
ax = fig.add_axes([.045, .125, .845, .165]); fig.text(.045, .322, "All sixteen winds", size=18, weight=600, color=INK); fig.text(.89, .322, "Average on each sidewalk, for the same traffic and wind speed", size=15, color=SOFT, ha="right")
order = [*range(9, 16), *range(0, 9)]; top = max(max(float(r["stop_side"]), float(r["other_side"])) for r in rows.values())
for i, k in enumerate(order):
    a, b = float(rows[k]["stop_side"]), float(rows[k]["other_side"]); u = rows[k]["upwind_side"]
    for j, (v, s) in enumerate(((a, "stop"), (b, "other"))): ax.bar(i + (j - .5) * .36, v, .32, color=PLUM if s == u else PALE if u != "none" else "#b9b3bb")
ax.set_xlim(-.6, 15.6); ax.set_ylim(0, top * 1.05); ax.set_yticks([]); ax.set_xticks(range(16)); SHORT = dict(north="N", south="S", east="E", west="W"); ax.set_xticklabels(["".join(SHORT[w] for w in __import__("re").findall("north|south|east|west", NICE[k])) for k in order], size=14, color=INK); ax.tick_params(length=0, pad=6)
for s in ("top", "left", "right"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#cccccc")
fig.text(.905, .245, "■", size=16, color=PLUM); fig.text(.922, .246, "Upwind side", size=13, color=INK); fig.text(.905, .21, "■", size=16, color=PALE); fig.text(.922, .211, "Downwind", size=13, color=INK); fig.text(.905, .168, "■", size=16, color="#b9b3bb"); fig.text(.922, .15, "Wind along\nthe street", size=13, color=INK)
fig.text(.045, .028, f"Maps seen from above, {ext[1] - ext[0]:.0f} m of street. The bus stop side is at the top, with a parked bus in gray. Simulated in OpenFOAM, not measured. 3D street: OpenStreet3D, built by Cyvl and contributors (CC BY 4.0).", size=11.5, color=SOFT)
fig.savefig(ROOT / "media/chart.png")
