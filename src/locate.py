"""District locations from OpenStreetMap (OSM), and distances to the two places that matter for location."""
# The raw file came from the Overpass API: every place=suburb/neighbourhood/quarter/village named in Riyadh. It is not in the
# repository, so a normal build uses the saved district_locations.csv.
import json
from pathlib import Path
import numpy as np
import pandas as pd
from load_raw import norm_ar

RAW, OUT = Path("data/raw/osm/riyadh_places.json"), Path("data/reference/district_locations.csv")
# Both points come from OSM: the center of Al Olaya district, and the New Murabba site (way 1540246528)
DOWNTOWN, GROWTH = (24.6923969, 46.6834325), (24.8106152, 46.5701815)
MAX_KM = 15        # a district must be within this distance of at least one of the two
OSM_SPELLING = {"الشفاء": "الشفا", "الصفاء": "الصفا"}
# Checked by hand. Laban: OSM labels the point "Hijrat Laban". Ash Shuhada: no district in OSM, so we use its namesake park.
UNCERTAIN = {"لبن": "OSM labels this point Hijrat Laban (the old village). Unconfirmed; treated as uncertain"}
MANUAL = {"الشهداء": (24.7910599, 46.7423309, "way", 333945367, "Not listed as a district in OSM. Uses Ash Shuhada Park as a stand-in. Unconfirmed; treated as uncertain")}

def km(lat, lon, point):
    """Straight-line distance on the globe (haversine)."""
    a, b, c, d = map(np.radians, (lat, lon, point[0], point[1]))
    h = np.sin((a - c) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((b - d) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(h))

def osm_places():
    rows = []
    for e in json.loads(RAW.read_text())["elements"]:
        p = e.get("center") or e; t = e["tags"]
        rows.append(dict(name=t.get("name:ar", t["name"]), lat=p["lat"], lon=p["lon"], osm_type=e["type"], osm_id=e["id"]))
    d = pd.DataFrame(rows); d["key"] = norm_ar(d.name); d["order"] = d.osm_type.map({"relation": 0, "way": 1, "node": 2})
    return d.sort_values(["order", "osm_id"])          # prefer a mapped boundary over a single point

def main():
    if not RAW.exists(): print("OSM file not present: using the saved", OUT); return
    o = osm_places()
    d = pd.read_csv("data/clean/district_quarter.csv")[["district_ar", "district_en"]].drop_duplicates().sort_values("district_en")
    d["key"] = norm_ar(d.district_ar).replace(OSM_SPELLING)
    d = d.merge(o.drop_duplicates("key").drop(columns=["name", "order"]), on="key", how="left")
    d["confidence"] = np.where(d.lat.notna(), "high", "not found"); d["note"] = ""
    for name, (lat, lon, t, i, note) in MANUAL.items():
        d.loc[d.district_ar.eq(name), ["lat", "lon", "osm_type", "osm_id", "confidence", "note"]] = [lat, lon, t, i, "uncertain", note]
    for name, note in UNCERTAIN.items(): d.loc[d.district_ar.eq(name), ["confidence", "note"]] = ["uncertain", note]
    # Would another OSM point with the same name change which side of the 15 km line the district falls on?
    o["inside"] = np.minimum(km(o.lat, o.lon, DOWNTOWN), km(o.lat, o.lon, GROWTH)) <= MAX_KM
    both = o.groupby("key").inside.nunique().gt(1); flip = d.key.isin(both[both].index) & d.confidence.eq("high")
    d.loc[flip, ["confidence", "note"]] = ["uncertain", "OSM has two points for this name on different sides of the 15 km line"]
    d["osm_id"] = d.osm_id.astype("Int64"); d.drop(columns="key").to_csv(OUT, index=False)
    print(d.confidence.value_counts().to_string())

def add_location(s):
    """Add both distances and a 15 km check to the district summary."""
    l = pd.read_csv(OUT)[["district_ar", "lat", "lon", "confidence"]].rename(columns={"confidence": "location_confidence"})
    s = s.merge(l, on="district_ar", how="left", validate="m:1")
    s["km_downtown"], s["km_growth"] = km(s.lat, s.lon, DOWNTOWN), km(s.lat, s.lon, GROWTH)
    s["km_nearest"] = s[["km_downtown", "km_growth"]].min(axis=1)
    near_d, near_g = s.km_downtown.le(MAX_KM), s.km_growth.le(MAX_KM)
    s["area"] = np.select([s.lat.isna(), near_d & near_g, near_d, near_g], ["Location not found", "Near both", "Near downtown", "Near growth side"], "Too far from both")
    return s

if __name__ == "__main__": main()
