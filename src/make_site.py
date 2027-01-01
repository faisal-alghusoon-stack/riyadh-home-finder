"""Build the interactive website (docs/index.html) from the results. One file, no server needed."""
import json, shutil
from pathlib import Path
import pandas as pd
from write_reports import site_sales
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
    f = json.loads(Path("reports/facts.json").read_text()); a, x = f["Apartment"], f["crosscheck"]
    tests = pd.read_csv("reports/sensitivity_schemes.csv").query("property_type == 'Apartment'")
    stay = pd.read_csv("reports/sensitivity.csv").query("property_type == 'Apartment'").set_index("district_en").iloc[:, -1]
    d = [dict(en=r.district_en, ar=AR_DISPLAY.get(r.district_ar, r.district_ar), lat=clean(r.lat, 5), lon=clean(r.lon, 5), kd=clean(r.km_downtown), kg=clean(r.km_growth), p=r.price_m2_h1_2025,
              g=r.price_change_pct, s=int(r.sales_h1_2025), v=r.price_variation_pct, q=[clean(v, 0) for v in q.loc[r.district_en]]) for r in s.itertuples()]
    return dict(d=d, per=PERIODS, city=[round(city[p]) for p in PERIODS],
                f=dict(up=a["districts_up"], n=a["districts_like_for_like"], tests=len(tests), gap=round(x["median_abs_diff_pct"], 1), xn=x["districts"], plain=f"{a['plain_average_same_districts']['change']:.1f}",
                       ranked=int(s.ranked.sum()), low=int(stay[["Laban", "An Nada", "Al Malqa"]].min()), least=int(tests.top10_kept.min()), nada=int(s.set_index("district_en").sales_h1_2024["An Nada"]))), a

def main():
    d, a = data()
    page = Path("templates/site.html").read_text()
    for k, v in {"__DATA__": json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"), "__REPO__": REPO_URL, "__URL__": SITE_URL, "__SALES__": f"{site_sales():,}", "__CITY__": f"{a['price_change_pct']:.1f}",
                 "__SAME__": f"{a['same_district_change_pct']:.1f}", "__C24__": f"{a['cheap_share_2024']:.0f}", "__C25__": f"{a['cheap_share_2025']:.0f}"}.items(): page = page.replace(k, v)
    out = Path("docs"); out.mkdir(exist_ok=True); (out / "index.html").write_text(page); (out / ".nojekyll").touch()
    for f in ("recommendation.pdf", "riyadh_homes_summary.pptx"):
        if Path(f"reports/{f}").exists(): shutil.copyfile(f"reports/{f}", out / f)

if __name__ == "__main__": main()
