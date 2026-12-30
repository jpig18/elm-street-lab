# Elm Street Lab

Simulations on one real street: Elm Street in Davis Square, Somerville, Massachusetts, from [OpenStreet3D](https://openstreet3d.org).

[![Two delivery robots on Elm Street](robot/media/share.jpg)](https://jpig18.github.io/elm-street-lab/robot/)

**[Delivery Robot RL on a Real-World Mesh](robot/)**: a delivery robot that learned to drive in a flat, simple world finishes 63 of 100 deliveries there, and 43 on a 3D mesh of Elm Street. One that practiced with real curbs finishes 61. All in simulation.

[Try it](https://jpig18.github.io/elm-street-lab/robot/) · [Read how it works](robot/README.md) · [Every setting](robot/ASSUMPTIONS.md)

[![Simulated flooding in Davis Square](flood/media/share.jpg)](https://jpig18.github.io/elm-street-lab/flood/)

**[Making Flood Detection Maps From 2 cm Accuracy Point Clouds](flood/)**: the same cloudburst over Davis Square on two maps. The national elevation map misses 83% of the ground that floods on a LiDAR point cloud that can see the curbs. A simulation, not a measurement.

[Play the storm](https://jpig18.github.io/elm-street-lab/flood/) · [Read how it works](flood/README.md) · [Every setting](flood/ASSUMPTIONS.md)

[![An idling van on Elm Street and its exhaust](air/media/share.jpg)](https://jpig18.github.io/elm-street-lab/air/)

**[Where the Exhaust Goes](air/)**: turn the wind, park an idling van, and see who breathes the exhaust. With traffic, the sidewalk the wind comes from gets more of it, in all 14 simulated winds that blow across the street. A simulation, not a measurement.

[Turn the wind](https://jpig18.github.io/elm-street-lab/air/) · [Read how it works](air/README.md) · [Every setting](air/ASSUMPTIONS.md)

`common/` is the street and the page parts. Python 3.12, no graphics card needed.

## Licence

The code is [MIT](LICENSE). The 3D street, buildings, trees and ground in `common/data/` come from:

- **OpenStreet3D**, built by Cyvl and contributors, CC BY 4.0
- **City of Somerville** building outlines, public domain
- **US Geological Survey 3DEP** LiDAR, for heights and trees, public domain
- **NOAA Atlas 14** rain tables and **USGS 3DEP** ground heights in `flood/data/`, public domain
- **NOAA/NWS and FAA** wind records, by way of the Iowa Environmental Mesonet, in `air/data/`, public domain
- **Inter**, the font in `common/inter.woff2`, SIL Open Font License 1.1

Built by [John Pignato](https://github.com/jpig18).
