# Elm Street Lab

Simulations on one real street: Elm Street in Davis Square, Somerville, Massachusetts, from [OpenStreet3D](https://openstreet3d.org).

[![Two delivery robots on Elm Street](robot/media/share.jpg)](https://jpig18.github.io/elm-street-lab/robot/)

**[Delivery Robot RL on a Real-World Mesh](robot/)**: a delivery robot that learned to drive in a flat, simple world finishes 63 of 100 deliveries there, and 43 on a 3D mesh of Elm Street. One that practiced with real curbs finishes 61. All in simulation.

[Try it](https://jpig18.github.io/elm-street-lab/robot/) · [Read how it works](robot/README.md) · [Every setting](robot/ASSUMPTIONS.md)

`common/` is the street and the page parts. Python 3.12, no graphics card needed.

## Licence

The code is [MIT](LICENSE). The 3D street, buildings, trees and ground in `common/data/` come from:

- **OpenStreet3D**, built by Cyvl and contributors, CC BY 4.0
- **City of Somerville** building outlines, public domain
- **US Geological Survey 3DEP** LiDAR, for heights and trees, public domain
- **Inter**, the font in `common/inter.woff2`, SIL Open Font License 1.1

Built by [John Pignato](https://github.com/jpig18).
