# Delivery Robot RL on a Real-World Mesh

![Two delivery robots on Elm Street](media/share.jpg)

**A delivery robot that learned to drive in a flat, simple world finishes 63 of 100 deliveries there. On Elm Street in 3D, the same robot finishes 43. Let it practice with real curbs and ramps instead, and it finishes 61.**

Same robot, same brain, same amount of practice. Every robot is tested on a part of the street it never practiced on.

[Send the robots somewhere](https://jpig18.github.io/elm-street-lab/robot/) · [Watch the film](media/walk.mp4) · [Get the numbers](results/comparisons.csv)

Built by [John Pignato](https://github.com/jpig18) on [OpenStreet3D](https://openstreet3d.org) and [MuJoCo](https://github.com/google-deepmind/mujoco), Google DeepMind's open source physics engine.

![Test drives on Elm Street: the robot that learned in a flat world, the one that learned with real curbs, and where they fail](media/chart.png)

## What I found

Deliveries finished out of 100, average of all robots trained. Each makes the same 200.

| The robot practiced with | On Elm Street | Worst to best robot | Robots |
| --- | --- | --- | --- |
| **Flat ground, random boxes** (the flat world) | **43** | 41 to 46 | 4 |
| **Real curbs and ramps, random boxes** | **61** | 55 to 66 | 4 |
| Made-up curbs and ramps, random boxes | 51 | 49 to 53 | 3 |
| Real curbs and real objects, always in the same place | 46 | 46 to 46 | 2 |
| Real objects on flat ground | 34 |  | 1 |
| *Not learned: plans its path on a flat map* | *31* | | |
| *Not learned: plans its path on the 3D street* | *99* | | |

- **Practice with real curbs wins most of it back.** The gap between the two main robots is 18 deliveries out of 100, and between 11 and 25 if you allow for luck in the training and in the choice of deliveries.
- **It isn't the curbs alone, or the clutter alone.** Take the objects off the real street and the flat-world robot finishes 98 of 100. Keep them but flatten the ground and it finishes 57. With both, it's 43. My guess is that a flat world never teaches a robot that it can't swing out into the road to get around a pole.
- **Real curbs taught more than my made-up ones.** Straight curbs with random ramps got a robot to 51. The gap to real curbs is 10, somewhere between 3 and 18. A better made-up street might close it.
- **Showing it the exact same street over and over doesn't work.** The robot that practiced among the real poles and benches finishes 46 on the other half of the street. I think it learned where things are instead of how to get around them.
- **As a map, the 3D street does even more.** A robot that doesn't learn, and just plans the shortest safe path, finishes 31 of 100 with a flat map of building outlines and 99 with the 3D street. I tuned its margins on this street, so take that as what's possible, not as a fair race.
- **The order holds in the other tests I ran,** with one robot of each kind and 100 deliveries: when touching things is allowed (52 against 70), on slippery ground (41 against 49), on bumpy ground (43 against 65), when the directions lead straight to the ramps (45 against 66). On slippery ground the lead gets much smaller.

## Why this matters

Robots learn in simulators first, because falling off a curb there is free. The question is whether what they learn still works outside.

- **Real places are different.** SidewalkBench, from UCLA and Coco Robotics, tested robot drivers in made-up scenes and in scans of real places. The differences "suggest a potential sim-to-real gap arising from variations in terrain geometry, camera observation, sidewalk layouts, and obstacle configurations, and we leave further narrowing this gap to future work". They also found that "identifying the ramp at the end of the crosswalk remains challenging for many models". ([SidewalkBench, 2026](https://arxiv.org/abs/2606.16953)) To be fair to made-up streets: theirs have curbs and ramps, and drivers that did well there also did well in the scans.
- **Curbs are the hard edge.** An MIT team running real door-to-door deliveries uses "0.10 m as a conservative upper bound on traversable step height" for its robot. ([Jia and How, 2026](https://arxiv.org/abs/2609.15014)) Most of the curb on Elm Street is higher than that.
- **Some simulators leave the curbs out.** Vid2Sim turns videos of real places into practice worlds, but "we further remove the ground plane of the scene", and "0 to 5 static objects are randomly sampled and placed between the agent starting point and goal point as obstacles". ([Vid2Sim, 2025](https://arxiv.org/abs/2501.06693)) My flat world follows that. Others, such as [URBAN-SIM](https://arxiv.org/abs/2505.00690) and [MetaUrban](https://arxiv.org/abs/2407.08725), add made-up slopes and steps, so flat is not what everyone does. That's why made-up curbs are in the table too.

A free 3D street gives you two things: an honest exam before the robot goes outside, and real curbs to practice on.

## What this does not show

- **No real robot drove anywhere.** This is a simulation. It says nothing about how good any company's robots are.
- **These are small brains with little practice.** 8 million steps on a laptop. More practice could change every number.
- **Touching anything counts as a failure.** Most failures are bumps into a pole, bench or planter. If a robot may bump and carry on, the numbers change (see `bumps` in [the results](results/variants.csv)).
- **Learning is luck, too.** The same recipe gives a different robot every time. The 4 flat-world robots finish 41 to 46 of 100, the 4 that had real curbs 55 to 66.
- **It is one block,** cut in two halves. The sidewalks in the model are perfectly flat, with no people, cars or snow.
- **The best robot wasn't the one the test was built around.** The plan was to compare the flat world with the full street. Real curbs with random boxes was one of the parts, and it came out on top. So treat it as a finding to repeat.

Every setting is in [ASSUMPTIONS.md](ASSUMPTIONS.md).

## Run it

Python 3.12, no graphics card. Training all robots takes a night on a laptop, one robot about 20 minutes.

```sh
cd robot && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python src/robot.py          # which curbs can it climb?
python src/make_worlds.py    # the practice worlds
python src/train_all.py 4    # learning, in a light simulator
python src/test_all.py 4     # the test, in MuJoCo
python src/report.py         # tables
python src/page.py && python src/chart.py    # the web page's files and the chart
cd .. && python -m http.server               # then open http://localhost:8000/robot/
```

`chart.py` needs the [Inter](https://github.com/google/fonts/tree/main/ofl/inter) variable font saved as `.cache/fonts/Inter.ttf` in the main folder. Everything else is downloaded for you.

When you click a sidewalk on the page, the two trained robots drive live in your browser, in the light simulator. The recorded deliveries and every number are from MuJoCo.

## What is in here

```
src/world.py      the street and the made-up worlds, on a 5 cm grid
src/env.py        the light simulator and the sensors
src/robot.py      the robot in MuJoCo
src/drive.py      the test, with what counts as arrived, hit and stuck
src/planner.py    the robot that plans instead of learning
results/          every comparison, and what the page loads
```

## Sources

| What | Source | Terms |
| --- | --- | --- |
| The 3D street, curbs, ramps and objects | [OpenStreet3D](https://openstreet3d.org), built by Cyvl and contributors | CC BY 4.0 |
| Building outlines and crosswalks | [City of Somerville](https://data.somervillema.gov/d/uzdd-gyjv) | Public domain |
| Bumps in real ground | OpenStreet3D's open LiDAR scan of Davis Square | CC BY 4.0 |
| Physics | [MuJoCo](https://github.com/google-deepmind/mujoco) 4.2.0 | Apache 2.0 |
| Learning | [stable-baselines3](https://github.com/DLR-RM/stable-baselines3) 2.9.2 | MIT |
| Size of the robot | [Published figures](https://wevolver.com/specs/starship-technologies-starship-robot) for a common delivery robot | |

Not affiliated with or endorsed by Google DeepMind, the City of Somerville or any robot company.
