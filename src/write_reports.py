"""Fill the report templates with numbers taken directly from the results."""
import json
from pathlib import Path
import pandas as pd

def context():
    f = json.loads(Path("reports/facts.json").read_text()); a, x = f["Apartment"], f["crosscheck"]
    s = pd.read_csv("data/clean/district_summary.csv"); q = pd.read_csv("data/clean/district_quarter.csv")
    s = s[s.property_type.eq("Apartment")]; d = s.set_index("district_en")
    sens = pd.read_csv("reports/sensitivity.csv").query("property_type == 'Apartment'").set_index("district_en").top10_share_pct
    sets = pd.read_csv("reports/sensitivity_schemes.csv").query("property_type == 'Apartment'").set_index("weights").top10_kept
    cc = pd.read_csv("reports/crosscheck_rega_moj.csv")
    pc = lambda v, n=1: f"{v:+.{n}f}%"
    grow = s[s.growth_rank.notna()].sort_values("growth_rank").head(6)
    row = lambda r: (f"| {r.district_en} · {r.district_ar} | SAR {r.price_m2_h1_2025:,.0f} | SAR {round(r.price_m2_h1_2025 * 140, -3):,.0f} | "
                     f"{pc(r.price_change_pct)} | {r.sales_h1_2025:,} | {sens[r.district_en]:.0f}% |")
    return dict(g1=pc(grow.price_change_pct.iloc[0]), g2=pc(grow.price_change_pct.iloc[1]), g3=pc(grow.price_change_pct.iloc[2]),
        top_table="\n".join(row(r) for r in s[s.value_rank.notna()].sort_values("value_rank").head(4).itertuples()),
        apt_price=f"{a['price_h1_2025']:,.0f}", apt_change=pc(a["price_change_pct"]).lstrip("+"), apt_same=pc(a["same_district_change_pct"]).lstrip("+"),
        apt_up=a["districts_up"], apt_like=a["districts_like_for_like"], cheap24=f"{a['cheap_share_2024']:.0f}%", cheap25=f"{a['cheap_share_2025']:.0f}%",
        growth_list=", ".join(f"{r.district_en} ({pc(r.price_change_pct)})" for r in grow.itertuples()), narjis=pc(d.price_change_pct["An Narjis"]),
        ukaz_share=f"{sens['Ukaz']:.0f}%", tuwaiq_share=f"{sens['Tuwaiq']:.0f}%", dar_share=f"{sens['Ad Dar Al Baida']:.0f}%", badr_share=f"{sens['Badr']:.0f}%", hazm_share=f"{sens['Al Hazm']:.0f}%",
        sahafah_n=d.sales_h1_2024["As Sahafah"], apt_s24=f"{a['sales_h1_2024']:,}", apt_s25=f"{a['sales_h1_2025']:,}",
        x_n=x["districts"], x_med=f"{x['median_abs_diff_pct']:.1f}%", x_max=f"{x['max_abs_diff_pct']:.0f}%", x_10=int(cc.difference_pct.abs().le(10).sum()),
        min_kept=sets.min(), detrend_kept=sets["Base weights, trend removed from stability"], all_sales=f"{q.sales.sum():,}", n_districts=q.district_en.nunique(),
        commit=Path("data/SOURCE_COMMIT.txt").read_text()[:10])

def main():
    c = context()
    for t, out in {"recommendation.md": "reports/recommendation.md", "README.md": "README.md", "INTERVIEW_GUIDE.md": "INTERVIEW_GUIDE.md", "CV_AND_LINKEDIN.md": "reports/CV_AND_LINKEDIN.md"}.items():
        Path(out).write_text((Path("templates") / t).read_text().format_map(c))

if __name__ == "__main__":
    main()
