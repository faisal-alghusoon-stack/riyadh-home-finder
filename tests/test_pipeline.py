import sys; sys.path.insert(0, "src")
import json, re, shutil, subprocess
from pathlib import Path
import numpy as np, pandas as pd, pytest
import analyze, clean, locate
from load_raw import load_metro, norm_ar

HAS_RAW = bool(list(Path("data/raw/rega").glob("Sales-*.csv")))
needs_raw = pytest.mark.skipif(not HAS_RAW, reason="raw files not downloaded")
SUMMARY = pd.read_csv("data/clean/district_summary.csv")
APT = SUMMARY[SUMMARY.property_type.eq("Apartment")].set_index("district_en")

def row(period, sales, price, area_each=100, district="A", ptype="Apartment"):
    return dict(property_type=ptype, district_ar=district, district_en=district, period=period, sales=sales, price_m2=price,
                total_value_sar=price * sales * area_each, total_area_m2=sales * area_each)

def test_average_is_weighted_by_area_not_by_row():
    d = pd.DataFrame([row("2024-Q1", 10, 1000), row("2024-Q2", 30, 2000)])
    assert analyze.pooled(d, analyze.H1_2024, "x")["price_m2_x"].iloc[0] == pytest.approx(1750)

def test_price_change_and_30_sales_rule():
    d = pd.DataFrame([row("2024-Q1", 30, 1000), row("2025-Q1", 30, 1100), row("2024-Q1", 29, 1000, district="B"), row("2025-Q1", 99, 1100, district="B")])
    s = analyze.summarize(d).set_index("district_en")
    assert s.price_change_pct["A"] == pytest.approx(10) and s.enough_sales["A"] and not s.enough_sales["B"]

def test_partial_quarter_never_enters_growth():
    d = pd.DataFrame([row("2024-Q1", 30, 1000), row("2025-Q1", 30, 1100)])
    extra = pd.concat([d, pd.DataFrame([row("2025-Q3", 500, 9000)])])
    assert analyze.summarize(extra).price_change_pct.iloc[0] == pytest.approx(analyze.summarize(d).price_change_pct.iloc[0])

def test_size_change_blocks_growth_ranking():
    d = pd.DataFrame([row("2024-Q1", 40, 1000, 200), row("2025-Q1", 40, 1600, 120)])
    s = analyze.summarize(d); assert s.enough_sales.iloc[0] and not s.like_for_like.iloc[0]

def test_rank_scale(): assert analyze.pct_rank(pd.Series([1, 2, 3]), high_is_good=False).tolist() == [100, 50, 0]
def test_weights_sum_to_one():
    for w in [tuple(analyze.WEIGHTS.values()), tuple(analyze.NO_LOCATION.values()), *analyze.OTHER_WEIGHTS.values()]: assert sum(w) == pytest.approx(1)

def test_cleaning_rules():
    d = pd.DataFrame(dict(property_type=["Apartment", "House", "Apartment"], n=[10, 2, 10], area=[1400, 9000, 1400],
                          price_m2=[6000, 5000, 100], avg_ppm=[5900, np.nan, 5900]))
    assert clean.bad_price(d).tolist() == [False, False, True]
    assert clean.bad_size(d).tolist() == [False, True, False]
    assert clean.contradicts_rega(d).tolist() == [False, False, True]

def test_log_counts_what_it_removes():
    log = clean.Log(); d = pd.DataFrame(dict(n=[5, 7]))
    assert len(log.drop(d, d.n.eq(7), "x", "rule", "n")) == 1 and log.rows[0]["sales_removed"] == 7

def test_distance_is_right():
    assert locate.km(24.0, 46.0, (25.0, 46.0)) == pytest.approx(111.2, abs=.1)
    assert locate.km(*locate.DOWNTOWN, locate.DOWNTOWN) == 0

def test_center_ignores_a_mosque_filed_under_the_wrong_district():
    m = pd.DataFrame(dict(key="a", lat=[24.70, 24.71, 24.72, 24.73, 26.00], lon=[46.60, 46.61, 46.62, 46.63, 48.00]))
    c = locate.centers(m).loc["a"]; assert (c.lat, c.lon, c.mosques) == (24.72, 46.62, 5)

def test_years_of_rent():
    """Hand calculation: 10 contracts at 200 and 30 at 300 average 275 a year. A price of 5,500 per m2 is then 20 years of rent."""
    r = pd.DataFrame(dict(district_ar="A", period=["2025-Q1", "2025-Q2", "2026-Q1"], contracts=[10, 30, 40], rent_m2=[200, 300, 220]))
    s = pd.DataFrame(dict(property_type=["Apartment", "House"], district_ar="A", price_m2_h1_2025=5500.0)); got = analyze.add_rent(s, r)
    assert got.years_of_rent[0] == pytest.approx(20) and pd.isna(got.years_of_rent[1])      # rents are for apartments only
    assert pd.isna(got.rent_change_pct[0])      # Q1 2025 has only 10 contracts, too few to compare

def test_shortlist_needs_a_high_score_and_a_stable_place():
    s = pd.DataFrame(dict(property_type=["Apartment"] * 3 + ["House"], district_en=list("ABCA"), value_rank=[1, 5, 6, 1]))
    share = pd.DataFrame(dict(property_type="Apartment", district_en=list("ABC"), top10_share_pct=[80, 74.9, 99]))
    assert analyze.shortlist(s, share).tolist() == [True, False, False, False]

def test_fixed_mix_uses_2024_weights():
    """Hand calculation: A 1000->1100 with 300 sales in 2024, B 2000->3000 with 100. (1100*300 + 3000*100) / (1000*300 + 2000*100) = 1.26"""
    s = pd.DataFrame(dict(property_type="Apartment", enough_sales=True, sales_h1_2024=[300, 100], sales_h1_2025=[100, 900], avg_size_h1_2024=100, avg_size_h1_2025=100,
                          price_m2_h1_2024=[1000, 2000], price_m2_h1_2025=[1100, 3000]))
    assert analyze.mix_effect(s)["Apartment"] == pytest.approx(26)
    # Plain average: 2024 = 1250, 2025 = (1100*100 + 3000*900) / 1000 = 2810
    assert analyze.same_districts(s)["change"] == pytest.approx((2810 / 1250 - 1) * 100)

def test_steady_growth_has_no_variation_once_trend_is_removed():
    d = pd.DataFrame([row(p, 20, 1000 + 100 * i) for i, p in enumerate(analyze.COMPLETE)])
    assert analyze.variation(d).iloc[0] > 10 and analyze.variation_without_trend(d).iloc[0] == pytest.approx(0, abs=1e-6)

def test_source_gap_direction(): assert analyze.gap_pct(90, 100) == pytest.approx(-10)

def test_ties_go_to_the_district_with_more_sales():
    d = pd.DataFrame(dict(property_type="Apartment", district_en=["A", "B", "C"], enough_data=True, like_for_like=True, km_nearest=5, km_downtown=5, km_kafd=5,
                          price_m2_h1_2025=[1, 3, 2], sales_h1_2025=[40, 80, 60], price_variation_pct=[5, 1, 3], price_change_pct=1))
    s = analyze.score(d).set_index("district_en")
    assert s.value_score.nunique() == 1 and s.value_rank.to_dict() == {"B": 1, "C": 2, "A": 3}

# Where the data comes from
def test_every_raw_file_comes_from_the_government_portal():
    src = pd.read_csv("data/sources.tsv", sep="\t"); hosts = set(re.findall(r"https?://([^/\"$]+)", Path("src/download.sh").read_text()))
    assert hosts == {"open.data.gov.sa"} and src.sha256.str.fullmatch(r"[0-9a-f]{64}").all() and not src.file.duplicated().any()
    uuid = r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}"; assert src.dataset.str.fullmatch(uuid).all() and src.resource.str.fullmatch(uuid).all()

def test_nothing_published_still_points_to_the_old_unofficial_copies():
    for f in [*Path("docs").glob("*.html"), *Path("app").glob("*.py"), *Path("src").glob("*"), *Path("sql").glob("*"), Path("reports/recommendation.md")]:
        if f.is_file(): assert not re.search("civillizard|openstreetmap|raw.githubusercontent", f.read_text(), re.I), f

@needs_raw
def test_fixed_points_are_the_ones_in_the_government_files():
    c = locate.centers(locate.mosques()).loc[norm_ar(pd.Series(["العليا"]))[0]]; assert (c.lat, c.lon) == locate.DOWNTOWN
    k = load_metro().query("station == 'KAFD'"); assert tuple(k[["lat", "lon"]].mean().round(4)) == locate.KAFD

# Checks on the real outputs
def test_laban_is_one_district():
    names = pd.read_csv("data/reference/district_names.csv").district_en
    assert "Dhahrat Laban" not in set(SUMMARY.district_en) | set(names) and SUMMARY[SUMMARY.district_en.eq("Laban")].property_type.tolist() == ["Apartment", "House"]

def test_rents_exist_for_every_ranked_district():
    r = APT[APT.ranked]; assert r.years_of_rent.between(10, 50).all() and r.rent_contracts_h1_2025.ge(30).all()
    assert SUMMARY[SUMMARY.property_type.eq("House")].years_of_rent.isna().all()

def test_no_ranked_district_has_an_uncertain_center():
    assert APT[APT.ranked].location_confidence.eq("high").all()

def site(expr):
    """Run the website's own JavaScript with its real data."""
    if not shutil.which("node"): pytest.skip("Node.js is not installed")
    page = Path("docs/index.html").read_text(); js = re.search(r"const D=(\{.*?\}), REPO=", page, re.S).group(1)
    code = re.search(r"function pct.*?(?=window\.rankDistricts)", page, re.S).group(0) + re.search(r"function calc\(\)\{.*?\n", page).group(0) + re.search(r"const PRE=.*?;\n", page, re.S).group(0)
    return json.loads(subprocess.run(["node", "-e", f"const D={js};let fit,S;{code};console.log(JSON.stringify({expr}))"], capture_output=True, text=True, check=True).stdout)

def test_website_starts_with_the_report_settings():
    w = analyze.WEIGHTS; assert site("PRE[0]") == pytest.approx([w["location"] * 50] * 2 + [w[k] * 100 for k in ("affordability", "activity", "stability")]) and site("LIM.cut") == locate.MAX_KM

def test_website_score_with_unequal_weights():
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and ranked").set_index("district_en"); r = analyze.pct_rank
    want = (35 * r(s.km_downtown, False) + 5 * r(s.km_kafd, False) + 30 * r(s.price_m2_h1_2025, False) + 10 * r(s.sales_h1_2025) + 20 * r(s.price_variation_pct, False)) / 100
    got = dict(site(f"rank([35,5,30,10,20],{locate.MAX_KM}).map(r=>[r.d.en,r.s])")); assert got == pytest.approx(want.to_dict())

def test_website_budget_keeps_only_affordable_districts():
    price = dict(site("(S={w:PRE[0],size:100,budget:600000,cut:15},calc(),fit.map(r=>[r.d.en,r.d.p*100]))"))
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and ranked")
    assert price and max(price.values()) <= 600000 and len(price) == s.price_m2_h1_2025.le(6000).sum()

def test_website_has_every_text_in_both_languages():
    page = Path("docs/index.html").read_text(); assert not re.search(r"__[A-Z0-9]+__", page)
    en, ar = page.split("\nen:{")[1].split("\nar:{"); keys = lambda x: set(re.findall(r'[,{\n](\w+):"', "{" + x.split("\nconst ")[0])); blanks = lambda x: set(re.findall(r"(?<!\$)\{(\w+)\}", x.split("\nconst ")[0]))
    assert keys(en) == keys(ar) and set(re.findall(r'data-t="(\w+)"', page)) <= keys(en)
    assert blanks(en) | blanks(ar) <= set(site("Object.keys(D.f)"))

def test_website_shows_the_same_shortlist_and_rents():
    assert site("D.pick") == APT[APT.shortlisted].sort_values("value_rank").index.tolist()
    got = {n: y for n, y in site("D.d.map(d=>[d.en,d.y])")}; assert got == pytest.approx(APT.loc[list(got)].years_of_rent.round(1).to_dict())

def test_website_ranks_exactly_like_python():
    s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and ranked").sort_values("value_rank")
    got = site(f"rank(PRE[0],{locate.MAX_KM}).map(r=>[r.d.en,r.s])")
    assert [g[0] for g in got] == s.district_en.tolist() and [g[1] for g in got] == pytest.approx(s.value_score.tolist())

def test_far_or_unlocated_districts_are_never_ranked():
    s = pd.read_csv("data/clean/district_summary.csv"); r = s[s.value_rank.notna()]
    assert r.km_nearest.le(locate.MAX_KM).all() and not s[s.lat.isna()].ranked.any()
    assert {"Tuwaiq", "Badr", "Ad Dar Al Baida"}.isdisjoint(r[r.property_type.eq("Apartment")].district_en)

def test_outputs_are_consistent():
    q, s = pd.read_csv("data/clean/district_quarter.csv"), pd.read_csv("data/clean/district_summary.csv")
    assert not q.duplicated(["property_type", "district_ar", "period"]).any()
    assert set(q.property_type) == {"Apartment", "House"}
    assert q.price_m2.between(500, 40000).all()
    assert s[s.value_rank.notna()][["sales_h1_2024", "sales_h1_2025"]].min().min() >= 30

@needs_raw
def test_cleaning_log_accounts_for_every_raw_sale():
    q = pd.read_csv("data/clean/district_quarter.csv"); log = pd.read_csv("reports/cleaning_log.csv").query("source == 'REGA'")
    assert log.sales_removed.sum() + q.sales.sum() == clean.load_rega().n.sum()

@pytest.mark.parametrize("state", [{}, {"ptype": "House"}, {"period": ("2024-Q3", "2025-Q3")}, {"rank_by_Apartment": "Fastest price growth"},
    {"rank_by_Apartment": "Closest to KAFD"}, {"rank_by_Apartment": "Fewest years of rent"}, {"rank_by_House": "Most sales", "ptype": "House"}, {"pick": 2}, {"ptype": "House", "pick": 5, "period": ("2025-Q3", "2025-Q3")}, {"rare": True}])
def test_dashboard_runs_for_every_filter(state):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/dashboard.py", default_timeout=60); state = dict(state); t = state.get("ptype", "Apartment")
    d = SUMMARY[SUMMARY.property_type.eq(t)]; n, rare = state.pop("pick", 0), state.pop("rare", False)
    d = d[d.sales_h1_2025.eq(0)].head(1) if rare else d.nlargest(n, "sales_h1_2025")
    for k, v in state.items(): at.session_state[k] = v
    if len(d): at.session_state[f"districts_{t}"] = (d.district_en + " · " + d.district_ar).tolist()
    at.run(); assert not at.exception and len(at.metric) == 4
