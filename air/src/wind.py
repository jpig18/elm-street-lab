"""How often the wind blows from each direction at Boston Logan, and how hard: ten years of hourly airport observations. Run: python src/wind.py"""
import csv, json, urllib.request
from pathlib import Path
import numpy as np
ROOT = Path(__file__).parents[1]; RAW = ROOT / "build/bos.csv"; AZIMUTH = 333.9           # compass direction of +X, from true north. The airport reports from true north too
URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=BOS&data=drct&data=sknt&year1=2016&month1=1&day1=1&year2=2025&month2=12&day2=31&tz=America/New_York&format=onlycomma&latlon=no&missing=M&trace=T&report_type=3"
if __name__ == "__main__":
    if not RAW.exists(): RAW.parent.mkdir(exist_ok=True); RAW.write_bytes(urllib.request.urlopen(URL).read())
    r = [(float(a["drct"]), float(a["sknt"]) * .514444) for a in csv.DictReader(open(RAW)) if a["drct"] != "M" and a["sknt"] != "M"]; d, s = np.array(r).T; ok = s > .5
    k = np.round((d - AZIMUTH) / 22.5).astype(int) % 16; out = []
    for i in range(16):
        m = (k == i) & ok; out.append(dict(k=i, wind_from_compass=round((AZIMUTH + 22.5 * i) % 360, 1), local_angle=(-22.5 * i) % 360, share=round(float(m.sum() / ok.sum()), 4), mean_ms=round(float(s[m].mean()), 2), harmonic_ms=round(float(1 / np.mean(1 / s[m])), 2)))
    info = dict(source="Iowa Environmental Mesonet, ASOS station BOS, 2016 to 2025, hourly", hours=len(s), calm=round(float(1 - ok.mean()), 4), mean_ms=round(float(s.mean()), 2), sectors=out)
    (ROOT / "data").mkdir(exist_ok=True); (ROOT / "data/wind.json").write_text(json.dumps(info, indent=1)); print(json.dumps(info, indent=1))
