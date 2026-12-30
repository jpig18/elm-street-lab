# Assumptions

Every version uses the same rain, mesh, walls and roughness. Only the ground heights change. The three things that decide the headline were fixed before the first run: water counts as flooding at 5 cm, only ground within 50 m of the middle of the square is counted, and the storm is the 10-year, one-hour one.

## Ground

| Item | Used | Why |
| --- | --- | --- |
| National map | USGS 3DEP 1/3 arc-second, tile n43w072, 23 March 2026. About 10 m | [NOAA authors](https://doi.org/10.5194/hess-28-1287-2024) call 10 m "the current standard resolution" for the seamless national data |
| Federal 1 m map | USGS 3DEP 1 m, `MA_CentralEastern_2021_B21` | The best federal map here |
| LiDAR point cloud | Ground points (kind 2) of OpenStreet3D's `davis-square` block, median on a 0.2 m grid, smoothed by 15 cm | |
| Lining them up | One constant for the whole scan, 7.929 m, the median difference from the 1 m map | The scan's zero isn't sea level. After that, half of the ground is within 2.0 cm of the 1 m map |
| Cleaning | Scan points more than 30 cm off the 1 m map are dropped (doorsteps, wall feet, things behind glass). So are points 8 cm or more under everything around them, which are reflections under cars | A curb is about 15 cm, so curbs stay |
| Gaps | Up to 1 m from a scan point, filled from its neighbours. Further, from the 1 m map. 9.7% of the counted ground was filled, 1.3% more than half a metre from a point | Filling every gap from the 1 m map instead is in the results |
| Surroundings | Past 58 m every version uses the federal 1 m map, blended over 4 m | So all three get the same water from the streets around. "National map for the surroundings too" is in the results |
| Buildings | City outlines, as walls, in every version. Rain on roofs is left out | Flat roofs usually drain inside. Not checked here |
| Davis T entrance | Added by hand as a wall, in every version | It isn't in the city layer, and its stairwell is a hole about 3 m deep in the federal 1 m map |

## Water

| Item | Used | Why |
| --- | --- | --- |
| Engine | ANUGA 4.2.0, full shallow water equations, DE0 scheme | Geoscience Australia and ANU, Apache 2.0 |
| Mesh | 60,169 triangles, up to about 60 cm a side in the square, up to 3 m² outside | A finer mesh, 105,671 triangles, is in the results |
| Rain | NOAA Atlas 14, Volume 10 Version 3, at 42.3965, -71.1224: 1.68 in (42.7 mm) in an hour for the 10-year storm, 2.63 in (66.8 mm) for the 100-year | Nested, so the worst 5, 10, 15 and 30 minutes are each 10-year too. The peak is 176 mm an hour for 5 minutes, from minute 25 |
| Soaking in | None | It is nearly all paved. Tree pits and planters are ignored |
| Roughness | Manning 0.013 everywhere | The composite value in [Ozdemir et al. (2013)](https://doi.org/10.5194/hess-17-4015-2013). 0.03 is in the results |
| Length | 70 minutes for the three main runs, 45 for the tests, 35 for the finer mesh | The deepest water comes between minutes 30 and 37, so the finer mesh on the national map may stop just short of its worst |
| Outer edge | Water falls off, 130 m from the middle | |
| Curb lines | OpenStreet3D's Somerville layer, moved up to 1.5 m to the step in the scan. The busway curbs and eight short links were drawn by hand | Only used to split sidewalk from road, never in the water |

## Storm drains

OpenStreet3D's Somerville `drains` layer has nothing within 1.8 km of Davis Square, and no openly licensed map of the catch basins turned up. So the main runs have no drains. That is what a blocked or overwhelmed drain looks like, and it is the same in every version. Two other runs test it:

- **18 mm an hour taken off the rain everywhere.** This is the [UK's default for its 2025 national map](https://www.gov.uk/government/publications/flood-risk-maps-for-surface-water-how-to-use-the-map/risk-of-flooding-from-surface-water-understanding-and-using-the-map).
- **Made-up catch basins** every 30 m along the city's curb lines, in the same places in every version, each taking up to one cubic foot a second (28 litres). That capacity is a guess.

In the catch basin runs, the water listed as unaccounted in `results/runs.csv` is what went down the basins.

## Planned and not finished

I ran out of time for three runs, and dropped them before seeing any result: the 100-year storm on the federal 1 m map, and the main storm with no water arriving from the streets around, on the national map and on the scan. `python src/simulate.py "map1 100-year" "map10 alone" "scan alone"` runs them.

## The page

Trees, traffic and shop interiors are hidden so you can see the street, and plain boxes stand behind the scanned fronts. The water lies on the scanned ground in every version, so only its depth changes. The waves, raindrops and reflections are decoration.
