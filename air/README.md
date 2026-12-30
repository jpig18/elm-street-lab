# Where the Exhaust Goes

![A van idling on Elm Street, its exhaust drifting along the sidewalk](media/share.jpg)

**A van idles at the curb. Who breathes it? On Elm Street in Somerville it depends on the wind, and not the way you would guess: with traffic, the sidewalk the wind comes *from* gets about 2 to 11 times as much exhaust as the one across the street. That held for all 14 winds I ran that blow across the street.**

You would think standing upwind keeps you clear. But the wind passes over the roofs, drops on the far side, and rolls back along the ground. It carries the exhaust with it.

[Turn the wind, park the van](https://jpig18.github.io/elm-street-lab/air/) · [Watch the film](media/walk.mp4) · [Get the numbers](results/sides.csv)

Built by [John Pignato](https://github.com/jpig18) on [OpenStreet3D](https://openstreet3d.org) and the open source wind simulator [OpenFOAM](https://www.openfoam.com).

![Traffic exhaust at nose height in a west wind and an east wind, and both sidewalks in all sixteen winds](media/chart.png)

## The page

Drag the dial to turn the wind. Set its speed. Park the van anywhere it fits along the curb, start the bus at its stop, or run traffic down the street. Put yourself on the sidewalk and see how much reaches you. Then turn the engine off and watch the air clear.

The haze is exhaust. The purple on the ground is how much of it hangs at nose height, 1 to 2 m up.

## What I found

How much of the traffic's exhaust the upwind sidewalk gets, compared with the downwind one, at nose height:

| Wind from | Upwind compared with downwind |
| --- | --- |
| North-northeast | 4.4 times as much |
| Northeast | 1.9 times as much |
| East-northeast | 3.0 times as much |
| East | 3.2 times as much |
| East-southeast | 5.0 times as much |
| Southeast | 4.6 times as much |
| South | 3.8 times as much |
| South-southwest | 2.1 times as much |
| Southwest | 5.5 times as much |
| West-southwest | 5.0 times as much |
| West | 5.5 times as much |
| West-northwest | 5.6 times as much |
| Northwest | 3.1 times as much |
| North | 11.2 times as much |
| Along the street, either way | Neither side is upwind |

- **It rolls back every time.** In all 14 winds the air near the ground moves the opposite way across the street from the air at the roofs.
- **Real streets do this too.** On a street in Hannover, Germany, instruments measured the same thing. Traffic pollution when the sampler's side was upwind was "considerably higher (about four times)" than when it was downwind ([Mazzeo, Venegas and Martin, 2007](https://www.redalyc.org/articulo.oa?id=56520106)). They call the upwind side "leeward", because its buildings shelter it.
- **An idling van or bus is messier.** Close to a tailpipe, being close matters most. The page lets you try it. I don't claim a rule for it.
- **Wind speed thins it out.** In this model, twice the wind means half the exhaust. The pattern stays the same.

## Why this matters

People wait, eat and push strollers a few feet from running engines. The US EPA says that near schools "limiting a vehicle's idling time can dramatically reduce these pollutants and children's exposure to them", and that children exposed to elevated levels "have an increased risk of developing asthma, respiratory problems and other adverse health effects" ([EPA Idle-Free Schools Toolkit](https://www.epa.gov/schools/idle-free-schools-toolkit-healthy-school-environment)). Massachusetts law limits unnecessary idling to five minutes ([Chapter 90, Section 16A](https://malegislature.gov/Laws/GeneralLaws/PartI/TitleXIV/Chapter90/Section16A)). OpenStreet3D has two "Do not idle" signs on this block.

A simulation like this can show people the part they can't see, and help decide where a bench, a bus stop, a pick-up spot or an air sensor should go.

## Does it hold up?

| Check | Upwind compared with downwind |
| --- | --- |
| Main result, 14 winds | 1.9 to 11.2 times |
| Exhaust mixes faster (Schmidt number 0.3) | 1.8 to 6.4 times |
| Exhaust mixes slower (0.9) | 1.8 to 24.5 times |
| West-northwest wind, coarse mesh | 5.8 times, against 5.6 |
| West-northwest wind, fine mesh | 2.6 times, against 5.6 |
| East-southeast wind, fine mesh | 3.6 times, against 5.0 |

- **The size is less certain than the direction.** On the finest mesh the gap shrinks: from 5.6 to 2.6 times for the west-northwest wind and from 5.0 to 3.6 times for the east-southeast wind. It never flips.
- **The question changed along the way.** I first planned a different measure, and it did not survive a finer mesh, so I dropped it. I chose this one after seeing the first eight winds. The eight winds in between were run afterwards as a test, with the question and the code fixed first. All eight came out the same way.
- **Against a wind tunnel.** I ran the same setup on a test street from the Karlsruhe Institute of Technology. The tunnel measured 3.7 times as much at the upwind wall without trees and 12 times with dense trees. The simulation gave 2.7 and 5.7. So it gets the direction right and tends to understate the gap. Its levels read 1.5 to 1.7 times too high ([validation.csv](results/validation.csv)).
- **The live page against OpenFOAM.** The page moves its own specks on OpenFOAM's wind. Compared with OpenFOAM's own exhaust for the same engines, 96% of the sidewalk lands within 2 times ([page_check.csv](results/page_check.csv)). That is why the page uses words, not decimals.

## What this does not show

- **Nobody measured the air on Elm Street.** This is a simulation. It says how exhaust spreads, not how much there is or whether it is harmful here.
- **Steady wind.** No gusts, no heat, no moving cars stirring the air. Below about 5 mph the rolling wind may not form, so the page stops there.
- **In-between winds are mixed.** Sixteen winds were simulated, 22.5 degrees apart. Between two of them the page blends. In a harder test, blending winds 45 degrees apart, 83% of the sidewalk still came within 2 times.
- **The van's body is not in the wind.** Only its exhaust is. The bus is always there and does block the wind.
- **All engines count the same.** One van, one bus, or all the traffic: each puts out one unit. A real diesel bus and a small car do not.
- **Small things are missing.** Poles, signs, chairs and curbs are too thin for this mesh. Trees have summer leaves.
- **One block.** Another street, with other heights and widths, can behave differently.

Every setting is in [ASSUMPTIONS.md](ASSUMPTIONS.md).

## Run it

Python 3.12, Docker and Node, no graphics card. One wind takes 8 to 13 minutes on 8 laptop threads.

```sh
cd air && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
src/foam.sh src/foam 'cd setCanopy && wmake; cd ../exhaustFoam && wmake'    # two small OpenFOAM programs
python src/wind.py        # the wind record
python src/scene.py       # the street, as one solid shape
python src/validate.py    # the wind tunnel check
python src/simulate.py    # wind and exhaust. Stop and start as you like
python src/report.py && python src/check_page.py && python src/chart.py
cd .. && python -m http.server    # then open http://localhost:8000/air/
```

## Sources

| What | Source | Terms |
| --- | --- | --- |
| The 3D street, its trees and storefronts | [OpenStreet3D](https://openstreet3d.org), built by Cyvl and contributors | CC BY 4.0 |
| Building outlines further out | [City of Somerville](https://data.somervillema.gov/d/uzdd-gyjv) | Public domain |
| Heights and tree crowns | US Geological Survey 3DEP LiDAR | Public domain |
| Wind at Boston Logan | NOAA/NWS and FAA stations, by way of the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/) | Public domain |
| Wind tunnel check | [CODASC](https://www.umweltaerodynamik.de/bilder-originale/CODA/CODASC.html), Laboratory of Building- and Environmental Aerodynamics, IfH, Karlsruhe Institute of Technology | © CODASC, KIT. Personal and scientific use, not included here |

This offering is not approved or endorsed by OpenCFD Limited, producer and distributor of the OpenFOAM software via www.openfoam.com, and owner of the OPENFOAM® and OpenCFD® trade marks.
