"""Fill the report templates with numbers taken directly from the results."""
import json
from pathlib import Path
import pandas as pd

def site_sales():
    """Apartment sales behind the website: districts with enough data, Q1 2024 to Q2 2025."""
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and enough_data")
    q = pd.read_csv("data/clean/district_quarter.csv").query("property_type == 'Apartment' and complete_quarter == 1")
    return int(q[q.district_en.isin(s.district_en)].sales.sum())

def ordinal(n): return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def rule_tests():
    t = pd.read_csv("reports/sensitivity_schemes.csv").query("property_type == 'Apartment'").set_index("test")
    return t.assign(top10=t.top10.str.split(", "))

def tests_passed(name):
    """How a district did in the rule changes. Stops the build if it ever leaves the top ten, because the text says it never does."""
    t = rule_tests(); assert t.top10.map(lambda x: name in x).all(), f"{name} left the top ten in a test: rewrite the text"
    return dict(tests=len(t), firsts=int(t.top10.str[0].eq(name).sum()), least=int(t.top10_kept.min()), nosteady=t.top10["No steady-price part"].index(name) + 1)

def check_wording(s, tests, city_years):
    """The report text depends on these facts. Stop if new data changes them."""
    val = s[s.value_rank.notna()].sort_values("value_rank"); top5 = val.district_en.head(5).tolist(); pick = val[val.shortlisted]
    assert top5[0] == "An Nada" and set(top5) == {"An Nada", "As Suwaidi", "Laban", "Al Yasmin", "Al Malqa"}, "Top five changed: rewrite the text"
    assert set(pick.district_en) == set(top5) - {"As Suwaidi"}, "Shortlist changed: rewrite the text"
    assert set(tests.top10["New Murabba instead of KAFD"][:5]) == set(top5), "New Murabba now gives a different top five: rewrite the text"
    score = val.set_index("district_en").value_score
    assert abs(score["Al Yasmin"] - score["Al Malqa"]) < 1 and score.iloc[1] - score.iloc[5] < 3, "Scores are no longer this close: rewrite the text"
    assert pick.years_of_rent.lt(city_years).all(), "A pick now costs more years of rent than the average: rewrite the text"

def context():
    f = json.loads(Path("reports/facts.json").read_text()); a, x, r = f["Apartment"], f["crosscheck"], f["rent"]
    s = pd.read_csv("data/clean/district_summary.csv"); q = pd.read_csv("data/clean/district_quarter.csv")
    s = s[s.property_type.eq("Apartment")]; d = s.set_index("district_en"); tests = rule_tests()
    sens = pd.read_csv("reports/sensitivity.csv").query("property_type == 'Apartment'").set_index("district_en").top10_share_pct
    cc = pd.read_csv("reports/crosscheck_rega_moj.csv"); city_years = a["price_h1_2025"] / r["city_rent_m2"]; check_wording(s, tests, city_years)
    pc = lambda v, n=1: f"{v:+.{n}f}%"
    grow = s[s.growth_rank.notna()].sort_values("growth_rank").head(6); val = s[s.value_rank.notna()].sort_values("value_rank")
    def row(z):
        name = f"**{z.district_en}**" if z.shortlisted else z.district_en
        return (f"| {name} · {z.district_ar} | SAR {z.price_m2_h1_2025:,.0f} | SAR {round(z.price_m2_h1_2025 * 140, -3):,.0f} | {z.km_downtown:.0f} km | {z.km_kafd:.0f} km | "
                f"{pc(z.price_change_pct)} | {z.sales_h1_2025:,} | {z.years_of_rent:.0f} | {sens[z.district_en]:.0f}% |")
    out = dict(top_table="\n".join(row(z) for z in val.head(5).itertuples()))
    for short, name in dict(nada="An Nada", yasmin="Al Yasmin", malqa="Al Malqa", laban="Laban", suwaidi="As Suwaidi", sahafah="As Sahafah", narjis="An Narjis").items():
        z = d.loc[name]
        out |= {f"{short}_price": f"{z.price_m2_h1_2025:,.0f}", f"{short}_s24": f"{z.sales_h1_2024:,}", f"{short}_s25": f"{z.sales_h1_2025:,}", f"{short}_change": pc(z.price_change_pct), f"{short}_years": f"{z.years_of_rent:.0f}",
                f"{short}_downtown": f"{z.km_downtown:.0f} km", f"{short}_kafd": f"{z.km_kafd:.0f} km", f"{short}_metro": f"{z.km_metro:.1f} km", f"{short}_rent_change": pc(z.rent_change_pct), f"{short}_share": f"{sens[name]:.0f}%" if name in sens else ""}
    far = lambda n: f"{d.km_nearest[n]:.0f} km"; plain = a["plain_average_same_districts"]; t = tests_passed("An Nada")
    return out | dict(g1=pc(grow.price_change_pct.iloc[0]), growth_list=", ".join(f"{z.district_en} ({pc(z.price_change_pct)})" for z in grow.itertuples()),
        apt_price=f"{a['price_h1_2025']:,.0f}", apt_change=pc(a["price_change_pct"]).lstrip("+"), apt_same=pc(a["same_district_change_pct"]).lstrip("+"), apt_up=a["districts_up"], apt_like=a["districts_like_for_like"],
        cheap24=f"{a['cheap_share_2024']:.0f}%", cheap25=f"{a['cheap_share_2025']:.0f}%", plain=f"{plain['change']:.1f}%", cov24=f"{plain['coverage_2024']:.0f}%", cov25=f"{plain['coverage_2025']:.0f}%",
        apt_s24=f"{a['sales_h1_2024']:,}", apt_s25=f"{a['sales_h1_2025']:,}", n_apts=f"{site_sales():,}", n_ranked=int(s.ranked.sum()), n_data=int(s.enough_data.sum()), n_far=int((s.enough_data & s.area.eq("Too far from both")).sum()),
        nada_rank0=int(d.rank_without_location["An Nada"]), tuwaiq_far=far("Tuwaiq"), badr_far=far("Badr"), dar_far=far("Ad Dar Al Baida"), suwaidi_out=f"{100 - sens['As Suwaidi']:.0f}%",
        n_tests=t["tests"], firsts=t["firsts"], nosteady=ordinal(t["nosteady"]), min_kept=t["least"], max_kept=int(tests.top10_kept.max()), pick_low=f"{int(sens[s[s.shortlisted].district_en].min())}%",
        x_n=x["districts"], x_med=f"{x['median_abs_diff_pct']:.1f}%", x_max=f"{x['max_abs_diff_pct']:.0f}%", x_10=int(cc.difference_pct.abs().le(10).sum()),
        city_years=f"{city_years:.0f}", city_yield=f"{100 / city_years:.1f}%", fast_years=f"{r['fastest10_years']:.0f}", slow_years=f"{r['other_years']:.0f}", rent_change=pc(r["city_change_pct"]).lstrip("+"), rent_contracts=f"{r['contracts_h1_2025']:,}", rented_size=f"{r['rented_size_m2']:.0f}", sold_size=f"{r['sold_size_m2']:.0f}", n_other=r["other_districts"], other_change=r["other_change_pct"], other_years_exact=r["other_years"],
        laban_same=f"{f['laban']['within_1km_pct']:.0f}%", mosques=f"{f['places']['mosques']:,}", n_files=len(pd.read_csv("data/sources.tsv", sep="\t")), all_sales=f"{q.sales.sum():,}", n_districts=q.district_en.nunique())

def main():
    c = context()
    for t, out in {"recommendation.md": "reports/recommendation.md", "README.md": "README.md", "INTERVIEW_GUIDE.md": "INTERVIEW_GUIDE.md", "CV_AND_LINKEDIN.md": "reports/CV_AND_LINKEDIN.md"}.items():
        if not (Path("templates") / t).exists(): continue      # private notes are not part of the public repository
        Path(out).write_text((Path("templates") / t).read_text().format_map(c))

if __name__ == "__main__":
    main()
