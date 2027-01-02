"""District centers and distances. Every coordinate comes from a government dataset."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from load_raw import load_metro, load_mosques, norm_ar

RAW, OUT, METRO = Path("data/raw/places"), Path("data/reference/district_locations.csv"), Path("data/reference/metro_stations.csv")
DOWNTOWN = (24.6891, 46.6776)      # center of Al Olaya, found the same way as every other district
KAFD = (24.7681, 46.6436)          # King Abdullah Financial District metro station: the business hub of the north
NEW_MURABBA = (24.81, 46.57)       # approximate, because no government dataset gives its coordinates. Used only in a stress test
MAX_KM = 15        # a district must be within this distance of downtown or KAFD
FEW_MOSQUES = 5    # with fewer than this, the center is marked uncertain

def km(lat, lon, point):
    """Straight-line distance on the globe (haversine)."""
    a, b, c, d = map(np.radians, (lat, lon, point[0], point[1]))
    h = np.sin((a - c) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((b - d) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(h))

def centers(m):
    """The middle (median) mosque position in each district. Mosques are where people live, and a median ignores a few filed under the wrong district."""
    return m.groupby("key").agg(mosques=("lat", "size"), lat=("lat", "median"), lon=("lon", "median")).round({"lat": 4, "lon": 4})

def mosques():
    m = load_mosques(); m["key"] = norm_ar(m.district)
    fix = pd.read_csv("data/reference/name_fixes.csv").query("source != 'MOJ'")
    m["key"] = m.key.replace(dict(zip(norm_ar(fix.name_in_file), norm_ar(fix.name_used)))); return m

def same_place(a, b, within=1):
    """Share (%) of district a's mosques that are within 1 km of a mosque filed under district b. Near 100 means two names for one area."""
    m = load_mosques(); k = norm_ar(m.district); x, y = (m[k.eq(norm_ar(pd.Series([n]))[0])] for n in (a, b))
    return float(np.mean([km(y.lat, y.lon, p).min() <= within for p in zip(x.lat, x.lon)]) * 100)

def main():
    if not any(RAW.glob("*.xlsx")): print("Location files not present: using the saved", OUT); return
    d = pd.read_csv("data/clean/district_quarter.csv")[["district_ar", "district_en"]].drop_duplicates().sort_values("district_en")
    d["key"] = norm_ar(d.district_ar); d = d.merge(centers(mosques()), on="key", how="left")
    stations = load_metro(); stations.to_csv(METRO, index=False); near = [km(stations.lat, stations.lon, (a, b)).min() for a, b in zip(d.lat, d.lon)]
    d["km_metro"] = np.round(near, 1)
    d["confidence"] = np.select([d.lat.isna(), d.mosques.lt(FEW_MOSQUES)], ["not found", "uncertain"], "high")
    d["mosques"] = d.mosques.astype("Int64"); d.drop(columns="key").to_csv(OUT, index=False)
    print(d.confidence.value_counts().to_string())

def place(s, hub=KAFD):
    """Distances to downtown and to a second hub. The stress tests swap the hub."""
    s = s.copy(); s["km_downtown"], s["km_kafd"] = km(s.lat, s.lon, DOWNTOWN), km(s.lat, s.lon, hub)
    s["km_nearest"] = s[["km_downtown", "km_kafd"]].min(axis=1); return s

def add_location(s):
    """Add the distances and the 15 km check to the district summary."""
    l = pd.read_csv(OUT)[["district_ar", "lat", "lon", "km_metro", "confidence"]].rename(columns={"confidence": "location_confidence"})
    s = place(s.merge(l, on="district_ar", how="left", validate="m:1"))
    near_d, near_k = s.km_downtown.le(MAX_KM), s.km_kafd.le(MAX_KM)
    s["area"] = np.select([s.lat.isna(), near_d & near_k, near_d, near_k], ["Location not found", "Near both", "Near downtown", "Near KAFD"], "Too far from both")
    return s

if __name__ == "__main__": main()
