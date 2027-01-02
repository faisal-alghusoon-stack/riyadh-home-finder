"""Build the interactive website (docs/index.html) from the results. One file, no server needed."""
import json, shutil
from pathlib import Path
import pandas as pd
from locate import DOWNTOWN, KAFD
from write_reports import ordinal, site_sales, tests_passed
REPO_URL = "https://github.com/faisal-alghusoon-stack/riyadh-home-finder"
SITE_URL = "https://faisal-alghusoon-stack.github.io/riyadh-home-finder/"      # docs/og.png is the picture shown when this link is shared
AR_DISPLAY = {"الإزدهار": "الازدهار", "الشفاء": "الشفا"}      # usual local spelling, display only
PERIODS = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2"]

def data():
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and enough_data")
    q = pd.read_csv("data/clean/district_quarter.csv").query("property_type == 'Apartment' and sales >= 10")
    q = q.pivot(index="district_en", columns="period", values="price_m2").reindex(columns=PERIODS)
    city = pd.read_csv("data/clean/citywide_quarter.csv").query("property_type == 'Apartment'").set_index("period").price_m2
    clean = lambda v, n=None: None if pd.isna(v) else (round(float(v), n) if n is not None else float(v))
    f = json.loads(Path("reports/facts.json").read_text()); a, x, r = f["Apartment"], f["crosscheck"], f["rent"]
    stay = pd.read_csv("reports/sensitivity.csv").query("property_type == 'Apartment'").set_index("district_en").top10_share_pct
    t = tests_passed("An Nada"); i = s.set_index("district_en"); pick = s[s.shortlisted].sort_values("value_rank").district_en.tolist()
    d = [dict(en=z.district_en, ar=AR_DISPLAY.get(z.district_ar, z.district_ar), lat=clean(z.lat, 4), lon=clean(z.lon, 4), kd=clean(z.km_downtown), kk=clean(z.km_kafd), m=clean(z.km_metro), p=z.price_m2_h1_2025,
              g=clean(z.price_change_pct if z.like_for_like else float("nan")), s=int(z.sales_h1_2025), v=z.price_variation_pct, y=clean(z.years_of_rent, 1), rc=clean(z.rent_change_pct, 1),
              q=[clean(v, 0) for v in q.loc[z.district_en]]) for z in s.itertuples()]
    metro = [g[["lat", "lon"]].values.tolist() for _, g in pd.read_csv("data/reference/metro_stations.csv").groupby("line")]
    facts = dict(up=a["districts_up"], n=a["districts_like_for_like"], gap=round(x["median_abs_diff_pct"], 1), xn=x["districts"], plain=f"{a['plain_average_same_districts']['change']:.1f}",
                 ranked=int(s.ranked.sum()), low=int(stay[pick].min()), suw=round(stay["As Suwaidi"]), nada=int(i.sales_h1_2024["An Nada"]), before=int(i.rank_without_location["An Nada"]), lab=round(f["laban"]["within_1km_pct"]), **t,
                 sah=round(i.years_of_rent["As Sahafah"]), nadaY=round(i.years_of_rent["An Nada"]), fast=round(r["fastest10_years"]), slow=round(r["other_years"]), cityy=round(a["price_h1_2025"] / r["city_rent_m2"]),
                 rentchg=f"{r['city_change_pct']:.1f}", nosteadyth=ordinal(t["nosteady"]), beforeth=ordinal(int(i.rank_without_location["An Nada"])), rsize=round(r["rented_size_m2"]), ssize=round(r["sold_size_m2"]), files=len(pd.read_csv("data/sources.tsv", sep="\t")), mosques=f"{f['places']['mosques']:,}")
    return dict(d=d, per=PERIODS, city=[round(city[p]) for p in PERIODS], pick=pick, dt=DOWNTOWN, kf=KAFD, metro=metro, f=facts), a

def main():
    d, a = data()
    page = Path("templates/site.html").read_text()
    for k, v in {"__DATA__": json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"), "__REPO__": REPO_URL, "__URL__": SITE_URL, "__SALES__": f"{site_sales():,}", "__CITY__": f"{a['price_change_pct']:.1f}",
                 "__SAME__": f"{a['same_district_change_pct']:.1f}", "__C24__": f"{a['cheap_share_2024']:.0f}", "__C25__": f"{a['cheap_share_2025']:.0f}"}.items(): page = page.replace(k, v)
    out = Path("docs"); out.mkdir(exist_ok=True); (out / "index.html").write_text(page); (out / ".nojekyll").touch()
    for f in ("recommendation.pdf", "riyadh_homes_summary.pptx"):
        if Path(f"reports/{f}").exists(): shutil.copyfile(f"reports/{f}", out / f)

if __name__ == "__main__": main()
