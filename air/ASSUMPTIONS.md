# Assumptions

**The question:** at nose height, does the sidewalk the wind comes from (upwind) get more of the traffic's exhaust than the one it blows towards (downwind), and by how much? Averages over each sidewalk, for the winds that blow across the street.

**How it was chosen, in order.** The first plan was a different measure, a square by square one. It did not survive a finer mesh, so it was dropped. Looking at the first eight winds, 45 degrees apart, showed that the upwind side got more in all six that cross the street. That is when this question was fixed, along with the code that answers it. The eight winds in between were run after that, as a test. The prediction was that the upwind side would get more in all eight. It did.

| Item | Used | Why |
| --- | --- | --- |
| Engine | OpenFOAM v2512 (`opencfd/openfoam-default:2512`): simpleFoam, steady RANS, standard k-epsilon | The usual tool and model for street air. `src/validate.py` checks it against a wind tunnel |
| Block | 840 by 800 m around Elm Street, 144 m tall, with 113 surrounding buildings | |
| Mesh | About 0.9 million cells. 0.5 m in the street, 1 to 8 m further out | West-northwest wind is run again at 0.69 m and 0.35 m, east-southeast at 0.35 m |
| Inlet | Standard logarithmic wind profile, 4 m/s at 10 m, ground roughness 0.5 m | A city around the block |
| Wind speed | Results are scaled: twice the wind, half the exhaust | True for exhaust that only rides along. Not for a near calm |
| Wind direction | Sixteen, 22.5 degrees apart. Elm Street points to compass 333.9 | |
| How often each wind blows | Ten years of hourly readings at Boston Logan airport. Only shown on the page's dial | The wind over these roofs will differ from the airport's |
| The street | The OpenStreet3D street: fronts, roofs, awnings, planters, seating, and trees | |
| Left out | Anything thinner than 0.6 m in two directions, sign plates, curb lines. 388 objects, 121 kept | Too small for a 0.5 m mesh |
| Ground | Flat | Curbs and the crown of the road are not in the mesh |
| Trees | Crowns are porous. Leaf area 1 m² per m³, drag coefficient 0.2 | "medium dense crowns (leaf area density LAD = 1 m2m-3)" ([AMS 2014](https://ams.confex.com/ams/94Annual/webprogram/Paper235235.html)). Summer leaves |
| Exhaust | Rides along with the air. No heat, no chemistry, nothing sticks to leaves | |
| Mixing | Turbulent Schmidt number 0.5 | "an appropriate turbulent Schmidt number for modeling dispersion in the urban neighborhood was determined as Sct = 0.5" ([Gromke and Blocken, 2015](https://agris.fao.org/search/en/records/65de423b63b8185d9ca7d499)). 0.3 and 0.9 are also run |
| Traffic | One even strip along the lane, 132 m long, from the ground to 1 m | |
| Bus | 12.2 m long, solid, always standing at the painted stop. Tailpipe low at the back corner on the road side | A guess. Buses differ, and many have the pipe on the roof, so that is also in [sides.csv](results/sides.csv) |
| Van | 6 m long, pipe low at the back. Its body does not block the wind | A guess, so it can be parked anywhere without a new simulation |
| Nose height | The average from 1 to 2 m up, on every square metre of sidewalk | Squares mostly inside an object are dropped |

## The live page

- It loads OpenFOAM's wind and mixing on a grid of 1.25 by 0.7 m, in 11 layers up to 16 m, for each of the sixteen winds. Between two winds it mixes them.
- Specks leave the pipe at a steady rate. Each moves with the wind at its spot, plus random steps the size of the turbulence there. They bounce off walls and the bus.
- How many specks pass a square metre at nose height says how much a person there breathes. The page forgets old counts within seconds, so the reading wobbles a little.
- **The words are mine, not a health scale.** "Almost none", "a little", "some", "a lot" and "way too much" split the range from the cleanest to the dirtiest spots near one engine. They compare spots with each other. They don't say what is safe.
- Time runs at twice real speed.

## Checks

- **Main result, 14 winds:** upwind gets 1.9 to 11.2 times as much.
- **Exhaust mixes faster (Schmidt number 0.3):** upwind gets 1.8 to 6.4 times as much.
- **Exhaust mixes slower (0.9):** upwind gets 1.8 to 24.5 times as much.
- **West-northwest wind, coarse mesh:** 5.8 times, against 5.6 on the main mesh.
- **West-northwest wind, fine mesh:** 2.6 times, against 5.6 on the main mesh.
- **East-southeast wind, fine mesh:** 3.6 times, against 5.0 on the main mesh.
- **The page's specks against OpenFOAM:** 96% of the sidewalk within 2 times, over 64 engines and winds. With each in-between wind left out and mixed from neighbours 45 degrees apart: 83%.
- **How that is counted:** spots with less than a fifth of the sidewalk's average count as a fifth, on both sides. There is next to nothing to breathe there, and a ratio of two tiny numbers says little. A few van cases match on amount but poorly on which spot is worst.

All runs stop at 250 steps. The fine ones had not calmed down as far as the others by then, so part of the change on the finest mesh may be the early stop.

**Not run:** crowns half and twice as thick, a winter street without leaves for every wind, and the wind tunnel check with the wind at 45 degrees.
