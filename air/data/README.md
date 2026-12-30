# Data

`wind.json` is made by `src/wind.py`: how often the wind blows from each of sixteen directions, and how fast, from ten years (2016 to 2025) of hourly readings at Boston Logan airport (station BOS).

Source: NOAA/NWS and FAA automated weather stations, public domain, downloaded from the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml), Iowa State University. Logan is about 6 miles from Elm Street and sits on open water. The street is not.

The street itself is read from OpenStreet3D's public files by `../common/street.py`. OpenStreet3D is built by Cyvl and contributors, CC BY 4.0.

The wind tunnel readings behind `results/validation.csv` are not here. `src/validate.py` downloads them from [CODASC](https://www.umweltaerodynamik.de/bilder-originale/CODA/CODASC.html) into `build/`. They are free for personal and scientific use, but not to pass on. © CODASC, KIT.
