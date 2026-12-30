"""Download what isn't in OpenStreet3D: the federal ground heights, the rain table and the curb lines. Run: python src/fetch.py"""
import json, re, sys, urllib.request
from pathlib import Path
import numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
DATA = Path(__file__).parents[1] / "data"; BASE = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/"
E, N, HALF = 325240., 4695995., 260          # UTM 19N, near the middle of the scan
FILES = {"dem10": BASE + "13/TIFF/historical/n43w072/USGS_13_n43w072_20260323.tif",      # the national map, 1/3 arc-second
         "dem1": BASE + "1m/Projects/MA_CentralEastern_2021_B21/TIFF/USGS_1M_19_x32y470_MA_CentralEastern_2021_B21.tif"}
for name, url in FILES.items():
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(url) as d:
        b = transform_bounds(32619, d.crs, E - HALF, N - HALF, E + HALF, N + HALF); w = from_bounds(*b, d.transform).round_offsets().round_lengths()
        a = d.read(1, window=w); t = d.window_transform(w); np.savez_compressed(DATA / f"{name}.npz", z=a, transform=np.array(t)[:6], epsg=d.crs.to_epsg() or 0, crs=d.crs.to_string()); print(name, a.shape, a.min(), a.max(), t.a, d.crs.to_string()[:60])
get = lambda u: urllib.request.urlopen(u, timeout=60).read().decode()
t = get("https://hdsc.nws.noaa.gov/cgi-bin/new/cgi_readH5.py?lat=42.3965&lon=-71.1224&type=pf&data=depth&units=english&series=pds")
q = json.loads(re.search(r"quantiles = (\[\[.*?\]\]);", t)[1].replace("'", '"')); dur = ["5", "10", "15", "30", "60"]; yr = [1, 2, 5, 10, 25, 50, 100, 200, 500, 1000]
(DATA / "atlas14.json").write_text(json.dumps(dict(source="NOAA Atlas 14 Volume 10 Version 3, 42.3965, -71.1224, partial duration series, inches", inches={str(y): {d: float(q[i][k]) for i, d in enumerate(dur)} for k, y in enumerate(yr)}), indent=1)); print((DATA / "atlas14.json").read_text()[:900])
