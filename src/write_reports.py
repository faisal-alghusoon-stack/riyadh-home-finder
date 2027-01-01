"""Fill the report templates with numbers taken directly from the results."""
import json
from pathlib import Path
import pandas as pd

def site_sales():
    """Apartment sales behind the website: districts with enough data, Q1 2024 to Q2 2025."""
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and enough_data")
    q = pd.read_csv("data/clean/district_quarter.csv").query("property_type == 'Apartment' and complete_quarter == 1")
    return int(q[q.district_en.isin(s.district_en)].sales.sum())

def context():
    f = json.loads(Path("reports/facts.json").read_text()); a, x = f["Apartment"], f["crosscheck"]
    s = pd.read_csv("data/clean/district_summary.csv"); q = pd.read_csv("data/clean/district_quarter.csv")
    s = s[s.property_type.eq("Apartment")]; d = s.set_index("district_en")
    sens = pd.read_csv("reports/sensitivity.csv").query("property_type == 'Apartment'").set_index("district_en").top10_share_pct
    sets = pd.read_csv("reports/sensitivity_schemes.csv").query("property_type == 'Apartment'").set_index("test").top10_kept
    cc = pd.read_csv("reports/crosscheck_rega_moj.csv")
    pc = lambda v, n=1: f"{v:+.{n}f}%"
    grow = s[s.growth_rank.notna()].sort_values("growth_rank").head(6)
    row = lambda r: (f"| {r.district_en} · {r.district_ar} | SAR {r.price_m2_h1_2025:,.0f} | SAR {round(r.price_m2_h1_2025 * 140, -3):,.0f} | "
                     f"{r.km_downtown:.0f} km | {r.km_growth:.0f} km | {pc(r.price_change_pct)} | {r.sales_h1_2025:,} | {sens[r.district_en]:.0f}% |")
    val = s[s.value_rank.notna()].sort_values("value_rank"); share = lambda n: f"{sens[n]:.0f}%"
    both = val[val.area.eq("Near both")].district_en.head(2).tolist()
    assert set(both) == {"An Nada", "Al Malqa"}, "Shortlist changed: rewrite the report text"
    # The report wording depends on these facts. Stop if new data changes them.
    assert set(val.head(3).district_en) == {"Laban", "An Nada", "Al Malqa"}, "Top 3 changed: rewrite the report text"
    far = lambda n: f"{d.km_nearest[n]:.0f} km"; price = lambda n: f"{d.price_m2_h1_2025[n]:,.0f}"
    return dict(g1=pc(grow.price_change_pct.iloc[0]), g2=pc(grow.price_change_pct.iloc[1]), g3=pc(grow.price_change_pct.iloc[2]),
        top_table="\n".join(row(r) for r in val.head(5).itertuples()),
        apt_price=f"{a['price_h1_2025']:,.0f}", apt_change=pc(a["price_change_pct"]).lstrip("+"), apt_same=pc(a["same_district_change_pct"]).lstrip("+"),
        apt_up=a["districts_up"], apt_like=a["districts_like_for_like"], cheap24=f"{a['cheap_share_2024']:.0f}%", cheap25=f"{a['cheap_share_2025']:.0f}%",
        growth_list=", ".join(f"{r.district_en} ({pc(r.price_change_pct)})" for r in grow.itertuples()), narjis=pc(d.price_change_pct["An Narjis"]),
        nada_share=share("An Nada"), malqa_share=share("Al Malqa"), laban_share=share("Laban"), yasmin_share=share("Al Yasmin"), suwaidi_share=share("As Suwaidi"),
        nada_price=price("An Nada"), malqa_price=price("Al Malqa"), laban_price=price("Laban"), laban_sales=d.sales_h1_2025["Laban"], nada_change=pc(d.price_change_pct["An Nada"]),
        nada_var=f"{d.price_variation_pct['An Nada']:.1f}%", nada_rank0=int(d.rank_without_location["An Nada"]), malqa_rank0=int(d.rank_without_location["Al Malqa"]),
        plain46=f"{a['plain_average_same_districts']['change']:.1f}%", cov24=f"{a['plain_average_same_districts']['coverage_2024']:.0f}%", cov25=f"{a['plain_average_same_districts']['coverage_2025']:.0f}%",
        nada_s24=d.sales_h1_2024["An Nada"], nada_s25=d.sales_h1_2025["An Nada"], malqa_s24=d.sales_h1_2024["Al Malqa"], malqa_s25=d.sales_h1_2025["Al Malqa"], n_apts=f"{site_sales():,}",
        tuwaiq_far=far("Tuwaiq"), badr_far=far("Badr"), dar_far=far("Ad Dar Al Baida"), n_ranked=int(s.ranked.sum()), n_data=int(s.enough_data.sum()), n_far=int((s.enough_data & s.area.eq("Too far from both")).sum()),
        n_tests=len(sets), max_kept=sets.max(),
        sahafah_n=d.sales_h1_2024["As Sahafah"], apt_s24=f"{a['sales_h1_2024']:,}", apt_s25=f"{a['sales_h1_2025']:,}",
        x_n=x["districts"], x_med=f"{x['median_abs_diff_pct']:.1f}%", x_max=f"{x['max_abs_diff_pct']:.0f}%", x_10=int(cc.difference_pct.abs().le(10).sum()),
        min_kept=sets.min(), detrend_kept=sets["Trend removed from stability"], all_sales=f"{q.sales.sum():,}", n_districts=q.district_en.nunique(),
        commit=Path("data/SOURCE_COMMIT.txt").read_text()[:10])

def main():
    c = context()
    for t, out in {"recommendation.md": "reports/recommendation.md", "README.md": "README.md", "INTERVIEW_GUIDE.md": "INTERVIEW_GUIDE.md", "CV_AND_LINKEDIN.md": "reports/CV_AND_LINKEDIN.md"}.items():
        if not (Path("templates") / t).exists(): continue      # private notes are not part of the public repository
        Path(out).write_text((Path("templates") / t).read_text().format_map(c))

if __name__ == "__main__":
    main()
