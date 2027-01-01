import sys; sys.path.insert(0, "src")
import numpy as np, pandas as pd, pytest
import analyze, clean, locate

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

# Checks on the real outputs
def test_website_ranks_exactly_like_python():
    import json, re, shutil, subprocess
    if not shutil.which("node"): pytest.skip("Node.js is not installed")
    page = open("docs/index.html").read()
    js = re.search(r"const D=(\{.*?\}), REPO=", page, re.S).group(1)
    code = re.search(r"function pct.*?(?=window\.rankDistricts)", page, re.S).group(0)
    w = analyze.WEIGHTS; five = [w["location"] * 50, w["location"] * 50, w["affordability"] * 100, w["activity"] * 100, w["stability"] * 100]
    out = subprocess.run(["node", "-e", f"const D={js};{code};console.log(JSON.stringify(rank({five},{locate.MAX_KM}).map(r=>[r.d.en,r.s])))"], capture_output=True, text=True, check=True).stdout
    site = dict(json.loads(out)); s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment' and ranked").set_index("district_en").value_score
    assert set(site) == set(s.index) and all(site[k] == pytest.approx(s[k]) for k in site)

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
    log = pd.read_csv("reports/cleaning_log.csv").query("source == 'REGA'")
    raw = clean.load_rega(); assert log.sales_removed.sum() + q.sales.sum() == raw.n.sum()

Q = pd.read_csv("data/clean/district_summary.csv")
@pytest.mark.parametrize("state", [{}, {"ptype": "House"}, {"period": ("2024-Q3", "2025-Q3")}, {"rank_by": "Fastest price growth"},
    {"rank_by": "Closest to growth side"}, {"rank_by": "Most sales", "ptype": "House"}, {"pick": 2}, {"ptype": "House", "pick": 5, "period": ("2025-Q3", "2025-Q3")}, {"rare": True}])
def test_dashboard_runs_for_every_filter(state):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/dashboard.py", default_timeout=60); state = dict(state); t = state.get("ptype", "Apartment")
    d = Q[Q.property_type.eq(t)]; n, rare = state.pop("pick", 0), state.pop("rare", False)
    d = d[d.sales_h1_2025.eq(0)].head(1) if rare else d.nlargest(n, "sales_h1_2025")
    for k, v in state.items(): at.session_state[k] = v
    if len(d): at.session_state[f"districts_{t}"] = (d.district_en + " · " + d.district_ar).tolist()
    at.run(); assert not at.exception and len(at.metric) == 4
