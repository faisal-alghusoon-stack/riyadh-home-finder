"""Build the interactive website (docs/index.html) from the results. One file, no server needed."""
import json, shutil
from pathlib import Path
import pandas as pd
REPO_URL = ""          # fill in after publishing, for example https://github.com/<user>/riyadh-homes
PERIODS = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2"]

def data():
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and enough_data")
    q = pd.read_csv("data/clean/district_quarter.csv").query("property_type == 'Apartment' and sales >= 10")
    q = q.pivot(index="district_en", columns="period", values="price_m2").reindex(columns=PERIODS)
    city = pd.read_csv("data/clean/citywide_quarter.csv").query("property_type == 'Apartment'").set_index("period").price_m2
    clean = lambda v, n=None: None if pd.isna(v) else (round(float(v), n) if n is not None else float(v))
    f = json.loads(Path("reports/facts.json").read_text()); a, x = f["Apartment"], f["crosscheck"]
    tests = pd.read_csv("reports/sensitivity_schemes.csv").query("property_type == 'Apartment'")
    d = [dict(en=r.district_en, ar=r.district_ar, lat=clean(r.lat, 5), lon=clean(r.lon, 5), kd=clean(r.km_downtown), kg=clean(r.km_growth), p=r.price_m2_h1_2025,
              g=r.price_change_pct, s=int(r.sales_h1_2025), v=r.price_variation_pct, q=[clean(v, 0) for v in q.loc[r.district_en]]) for r in s.itertuples()]
    return dict(d=d, per=PERIODS, city=[round(city[p]) for p in PERIODS],
                f=dict(up=a["districts_up"], n=a["districts_like_for_like"], tests=len(tests), gap=round(x["median_abs_diff_pct"], 1), xn=x["districts"])), a

def main():
    d, a = data(); total = pd.read_csv("data/clean/district_quarter.csv").sales.sum()
    page = Path("templates/site.html").read_text()
    for k, v in {"__DATA__": json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"), "__REPO__": REPO_URL, "__SALES__": f"{total:,}", "__CITY__": f"{a['price_change_pct']:.1f}",
                 "__SAME__": f"{a['same_district_change_pct']:.1f}", "__C24__": f"{a['cheap_share_2024']:.0f}", "__C25__": f"{a['cheap_share_2025']:.0f}"}.items(): page = page.replace(k, v)
    out = Path("docs"); out.mkdir(exist_ok=True); (out / "index.html").write_text(page); (out / ".nojekyll").touch()
    for f in ("recommendation.pdf", "riyadh_homes_summary.pptx"): shutil.copyfile(f"reports/{f}", out / f)

if __name__ == "__main__": main()
