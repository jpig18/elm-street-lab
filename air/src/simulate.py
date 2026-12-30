"""Solve the wind and the exhaust on Elm Street: sixteen wind directions, then the checks. About 12 minutes a direction on 8 laptop threads. Run: python src/simulate.py [part of a name]

It can be stopped and started again: finished cases are kept.
"""
import sys
from flow import *
from scene import crowns, BUS
WIND = json.loads((ROOT / "data/wind.json").read_text())["sectors"]
TREES = [(t["c"], (t["r"], t["r"], t["h"])) for t in crowns()]
rear = BUS["x"][1]; LANE = ((-88, -1.9, 0), (44, .1, 1)); LOW = ((rear + .1, 3.4, .2), (rear + .7, 4.0, .8)); ROOF = ((rear - .9, 3.6, 3.3), (rear - .3, 4.2, 3.9))
VANS = {f"van_{n}": ((x, y - .3, .2), (x + .6, y + .3, .8)) for n, x, y in (("stop_west", -67, 4.6), ("stop_east", 23, 4.6), ("other_west", -57, -4.6), ("other_east", 13, -4.6))}      # to check the page's own specks against
SOURCES = {"lane": LANE, "bus": LOW, "roof": ROOF, "lane_sct03": (*LANE, .3), "lane_sct09": (*LANE, .9)}


def make(name, base):
    n = round(144 / base); mesh(name, (-440, 400, -400, 400), (-184, 144, -152, 152), base, (n * base, n), inside=(.313, .217, 60.1),
        boxes=[(4, (-98, -11.5, 0), (54, 11.5, 9)), (3, (-108, -17, 0), (64, 17, 15)), (2, (-190, -158, 0), (150, 158, 14)), (1, (-240, -210, 0), (200, 210, 32))],
        stls=[("street.stl", "walls", 4), ("ring.stl", "ring", 2), ("bus.stl", "bus", 4)])


def case(k, grid="", trees=True):
    name = f"wind_{k:02d}{grid}{'' if trees else '_bare'}"; meshed = "street" + grid
    if len(sys.argv) > 1 and not any(a in name for a in sys.argv[1:]): return
    if not (BUILD / f"mesh/{meshed}/log.check").exists(): make(meshed, {"_fine": 8 / 2 ** .5, "_coarse": 144 / 13}.get(grid, 8.))
    solve(name, meshed, WIND[k]["local_angle"], {**SOURCES, **(VANS if k % 2 else {})}, TREES if trees else None, end=250)


if __name__ == "__main__":
    for k in (14, 10, 12, 0, 6, 4, 2, 8): case(k)                                 # every 45 degrees, most common first
    for k in (13, 11, 15, 1, 3, 5, 7, 9): case(k)                                 # the ones in between
    case(14, "_coarse"); case(14, "_fine"); case(6, "_fine")                      # other mesh sizes, for one wind from each side
