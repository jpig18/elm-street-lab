# Making Flood Detection Maps From 2 cm Accuracy Point Clouds

**A curb is about 15 cm tall, and it steers the water. The national elevation map has one ground height every 10 metres. So I ran the same cloudburst over Davis Square twice: once on that map, and once on a LiDAR point cloud of the street, which has the curbs. The map misses 83% of the ground that floods on the LiDAR.**

"Floods" means 5 cm of water or more at the worst moment. The storm is the kind that comes about once in 10 years: 43 mm of rain in an hour. It's a simulation. Nobody measured the water.

[Play the storm, and click the street](https://jpig18.github.io/elm-street-lab/flood/) · [Watch the film](https://jpig18.github.io/elm-street-lab/flood/media/walk.mp4) · [Get the numbers](results/comparisons.csv)

By [John Pignato](https://github.com/jpig18), on [OpenStreet3D](https://openstreet3d.org) and [ANUGA](https://github.com/anuga-community/anuga_core), the open source flood engine from Geoscience Australia and the Australian National University.

![Simulated flooding in Davis Square on the national map, on the LiDAR point cloud, and the gap between them](media/chart.png)

## What I found

| Ground | Floods | Of what floods on the LiDAR scan, this map misses | Of what this map floods, stays drier on the LiDAR scan |
| --- | --- | --- | --- |
| National map, about 10 m | 375 m² | **83%** | 57% |
| Federal 1 m map | 831 m² | 31% | 24% |
| LiDAR point cloud | 914 m² | | |

- **The best federal map does far better.** At 1 m, the curbs are blurred but still there, and it misses 31%. If your town has a 1 m map, use it.
- **The two still part ways where it matters most.** On the sidewalk, the 1 m map misses 41% of what floods on the LiDAR scan. In water 10 cm or deeper, it misses 49%.
- **On the national map the water isn't held by curbs.** 181 m² of road floods, against 703 m² on the LiDAR scan, where it runs along the gutters and collects against the curb.
- **The national map's deepest pond is false.** It is the stairwell of the Davis T station, smeared across the plaza.
- **The difference is in the fine detail.** I blurred the scan itself to 10 m, and it misses 84%, about the same as the national map. Then I added the scan's fine shape to the national map. The miss drops to 14%, though that version floods more ground than the scan does.
- **At 1 m, blur is only part of it.** The scan blurred to 1 m misses 11%, against 31% for the federal 1 m map. The rest is something else about that map. It is from a 2021 survey and the scan is from 2025, and I haven't worked out how much of it is the street changing.
- **A bigger storm narrows the gap.** In a storm that comes about once in 100 years, 67 mm in an hour, the national map misses 58%. More of the street is under water whichever map you use.

## How sure is this?

| Test | National map misses |
| --- | --- |
| Main run | 83% |
| Finer mesh | 85% |
| Gaps in the scan filled from the 1 m map | 82% |
| 18 mm an hour taken off for drains | 92% |
| Made-up catch basins every 30 m | 97% |
| National map for the streets around the square too | 74% |
| Rougher ground | 69% |
| 100-year storm | 58% |

For scale, here is how much the scan disagrees with itself:

| Noise | Misses |
| --- | --- |
| Half of the scan's points against the other half | 9% |
| Finer mesh, LiDAR scan | 8% |
| Finer mesh, national map | 6% |
| Gaps filled from the 1 m map instead | 5% |

Change what counts as flooding and it is 59% at 3 cm, 90% at 7.5 cm and 93% at 10 cm. The water that fell, left and stayed adds up to within a billionth in every run without catch basins. Three more runs were planned and not finished. They are listed in [ASSUMPTIONS.md](ASSUMPTIONS.md).

## Why it matters

A map of where rain collects is only as good as the ground under it. On a street, the studies say the small stuff steers the water:

- **Planes don't see curbs.** "While aerial lidar offers broad spatial coverage, it does not resolve fine-scale topographic features such as street curbs or shallow depressions common in urban environments." The team filled the gap with a handheld scanner, and watched real floods with trail cameras. ([Dale et al., 2026](https://doi.org/10.5194/hess-30-2183-2026))
- **Curbs change the flood.** A study in Alcester, England, found that going from 1 m to 10 cm ground "significantly affects modelled water depth, extent, arrival time and velocity", because "road cambers and street kerbs" show up better. ([Ozdemir et al., 2013](https://doi.org/10.5194/hess-17-4015-2013))
- **10 m is the national standard.** Authors from NOAA call it "the current standard resolution" of the seamless national data. For rivers they found "no significant overall effect" on flood extent between 3 and 20 m. A street is a different problem. ([Aristizabal et al., 2024](https://doi.org/10.5194/hess-28-1287-2024))

I'm not the first to flood a laser-scanned street. This point cloud is free to download, and so is every step here.

## What this does not show

- **It is a simulation, not a forecast.** Nobody checked it against a real storm. It shows that the answer depends on the ground, and that a scan with curbs gives a different one.
- **There are no storm drains in the main runs.** I found no open map of the ones here. Think of it as the drains being blocked or full. Two of the tests above put drains in, and the gap got wider.
- **Rain on roofs is left out,** as if roof drains took it all.
- **It is one square,** 100 m across, and one kind of storm.
- **The scan has gaps.** 9.7% of the counted ground had no scan point and was filled in, most of it within half a metre of a real one. The scan is from November 2025.
- **Don't use it to judge any building.** Doorsteps, basements and drains decide that, and none are here.

Every setting is in [ASSUMPTIONS.md](ASSUMPTIONS.md).

## Run it

Python 3.12. The main three runs take about an hour each on one core of a quiet laptop, and the full set of tests runs overnight. The scripts share `common/street.py` with the other projects in this repo.

```sh
git clone https://github.com/jpig18/elm-street-lab && cd elm-street-lab/flood
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

python src/fetch.py       # federal ground heights and the rain table (already in data/)
python src/ground.py      # three versions of the ground
python src/simulate.py scan map10 map1    # or no names, for every run
python src/report.py      # tables, chart and the file behind the web page
cd .. && python -m http.server     # then open http://localhost:8000/flood/
```

## What is in here

```
src/          fetch, build the ground, find the curbs, simulate, report
data/         federal ground heights, rain depths and curb lines
results/      every comparison, every run's water balance, and what the page loads
index.html    the page you can click
```

## Where the data comes from

| What | Source | Terms |
| --- | --- | --- |
| LiDAR point cloud and curb lines | [OpenStreet3D](https://openstreet3d.org), built by Cyvl and contributors | CC BY 4.0 |
| Ground heights, 10 m and 1 m | US Geological Survey 3D Elevation Program | Public domain |
| Rain | [NOAA Atlas 14](https://hdsc.nws.noaa.gov/pfds/), Volume 10 | Public domain |
| Building outlines | [City of Somerville](https://data.somervillema.gov/d/uzdd-gyjv) | Public domain |

This is a personal project. It isn't affiliated with or endorsed by the City of Somerville, the MBTA, USGS, NOAA or the makers of ANUGA.
