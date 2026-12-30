# Assumptions

Set before the results, except where noted at the end.

## The robot

| Item | Used | Why |
| --- | --- | --- |
| Size and weight | 0.72 x 0.67 m over the wheels, 35 kg, six wheels | Close to the [published figures](https://wevolver.com/specs/starship-technologies-starship-robot) for a common delivery robot (697 x 569 mm, 35 kg, 6 km/h). It is a generic robot, not a model of theirs |
| Speed | Up to 1.5 m/s forward, 0.5 m/s back | A walking pace. 6 km/h is 1.67 m/s |
| Wheels | 12 cm radius, 12 N·m each, friction 0.8 | A guess, tuned so that it climbs what a real one does |
| Steps it can climb | 8 cm always, 10 cm nearly always, 18 cm never | From driving it at steps in MuJoCo (`src/robot.py`), at three speeds and three angles. An MIT team uses [0.10 m](https://arxiv.org/abs/2609.15014) as the limit for their delivery robot |
| Sensors | 36 distances all around, up to 6 m. 45 ground heights from 0.5 to 2.4 m ahead. 2 cm and 1 cm of noise | Stands in for a laser scanner and a depth camera. It doesn't see images |
| Directions | The middle of the sidewalk, crossing at Somerville's crosswalk points | What a walking map gives. The crosswalk points are 1.3 to 1.7 m from the ramps, and I didn't fix that |

## The learning

| Item | Used | Why |
| --- | --- | --- |
| Method | PPO from stable-baselines3 2.9.2, two layers of 128 | The usual method for this. [MetaUrban](https://arxiv.org/abs/2407.08725) uses PPO too |
| Practice | 8 million steps of 0.2 s, about 18 days of driving, for every robot | |
| Rewards | +10 for arriving, -10 for failing, plus progress, minus jerky steering | After [Vid2Sim](https://arxiv.org/abs/2501.06693) |
| Where it learns | A light simulator, not MuJoCo. The robot stops at a step above a limit drawn from 9 to 13 cm | About 100 times faster. All reported results are driven in MuJoCo |
| Robots | 4 pairs each for the flat world and real curbs, 3 for made-up curbs, 2 for the full street, 1 for real objects only | Learning is random. One robot proves little |

## The worlds

| World | Ground | Objects |
| --- | --- | --- |
| Flat world (the plain version) | Flat | Boxes in random places: as many as the real street has, in the same sizes. 32 layouts |
| Full street | Real curbs and ramps | The real ones, plus a few random boxes. 32 layouts |
| Made-up curbs | Straight curbs of random height, with a ramp somewhere near each crossing | Random boxes |
| **Real curbs** (the blue robot) | Real curbs and ramps | The same random boxes as the flat world |
| Real objects only | Flat | The real ones, plus a few random boxes |

All of them have the real building outlines and the same directions. The flat world follows Vid2Sim, which removes the ground of its scenes and places 0 to 5 random objects on the way. Mine has more, so it is harder than usual. Newer simulators such as [URBAN-SIM](https://arxiv.org/abs/2505.00690) do have made-up curbs and ramps, which is why "made-up curbs" is in here.

## The test

- **The street is cut in two at x = -18.6 m.** A robot that learned on the west half is tested on the east half, and the other way round. Neither sees any part of its test. One robot in the tables is a pair: one brain trained on each half.
- **200 deliveries,** 100 on each half, between random doors at least 10 m apart. Every robot gets the same ones.
- **Arrived** means within 0.5 m of the door, as in Vid2Sim.
- **Hit** means the body touches anything but the ground. That ends the delivery. A real robot would often bump and carry on, so that is tested too.
- **Stuck** means it hasn't moved half a metre in 15 seconds. **Tipped** is leaning over 45 degrees. **Late** is over a minute plus twice the time it should take.
- **In the flat world** the same 200 deliveries are driven through 10 new layouts of random boxes that no robot practiced in. Three of the four flat-world robots took this test.
- **The planner** isn't learned. It gets a full map and plans the shortest safe path. It shows what is possible, and I tuned its safety margins on this same street, so it isn't a fair competitor.

## The street

- The model's sidewalks are perfectly flat and nobody is walking on them. One test adds bumps of 12 mm, the median from the open LiDAR scan of the next stretch of Elm Street (`src/roughness.py`).
- Tree crowns, people, cars and doors that open are left out.

## Changed along the way

- **The headline.** The plan was to compare the flat world with the full street. The robot that practiced on the full street did about as badly as the flat one, I think because it only ever saw one arrangement of poles and benches. The robot with real curbs and random boxes was planned as one of the parts, to see what matters, and it did best. The blue robot is that one.
- **The flat world test** was added after the first robots had been tested on the street. It shows how well the robot does at home.
- **The random boxes** at first could block the whole sidewalk, which made some practice errands impossible. By then I had seen one flat-world robot tested on each half. Now a box is only placed if every door can still be reached, in every world, and all robots were trained again from scratch.
- **The planner** first had smaller safety margins and hit the same post again and again. I widened them.
- **Smaller test.** The plan was 5 robots of each main kind, 3 of the others, and 400 deliveries. The laptop was busy, so it became fewer robots and the first 200 deliveries. A robot that practiced with buildings only and no objects was planned and not completed.
