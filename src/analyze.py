"""Phase 3: district summary, value score, sensitivity test and REGA-MOJ cross-check."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from load_raw import load_mosques, norm_ar
from locate import add_location, place, same_place, DOWNTOWN, MAX_KM, NEW_MURABBA

MIN_SALES = 30
H1_2024, H1_2025 = ["2024-Q1", "2024-Q2"], ["2025-Q1", "2025-Q2"]
COMPLETE = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2"]
MIN_QUARTER_SALES, MIN_QUARTERS = 10, 4      # for the stability measure
WEIGHTS = {"location": 0.40, "affordability": 0.30, "activity": 0.15, "stability": 0.15}
NO_LOCATION = {"affordability": 0.50, "activity": 0.25, "stability": 0.25}     # the first version of the score, kept for comparison
MAX_SIZE_CHANGE = 20     # percent; beyond this, different homes were sold, so price change is not like for like
OTHER_WEIGHTS = {"Equal weights": (.25, .25, .25, .25), "Location matters most": (.55, .25, .10, .10),
                 "Price matters most": (.25, .50, .125, .125), "Activity matters most": (.30, .20, .35, .15), "Stability matters most": (.30, .20, .15, .35)}
RENT_THEN, RENT_NOW = ["2025-Q1"], ["2026-Q1"]      # same season, one year apart; the newest district figures of any kind
SHORTLIST_RANK, SHORTLIST_SHARE = 5, 75     # top five by score, and still in the top ten in at least 75% of random weightings
KEYS = ["property_type", "district_ar", "district_en"]

def pooled(d, periods, suffix):
    """Area-weighted average price: total value / total area."""
    g = d[d.period.isin(periods)].groupby(KEYS)[["sales", "total_value_sar", "total_area_m2"]].sum()
    return pd.DataFrame({f"sales_{suffix}": g.sales, f"price_m2_{suffix}": g.total_value_sar / g.total_area_m2,
                         f"avg_size_{suffix}": g.total_area_m2 / g.sales})

def variation(d):
    """Typical swing of the quarterly price around its own average (lower = steadier)."""
    x = d[d.period.isin(COMPLETE) & d.sales.ge(MIN_QUARTER_SALES)].groupby(KEYS).price_m2
    return (x.std() / x.mean() * 100).where(x.size() >= MIN_QUARTERS).rename("price_variation_pct")

def variation_without_trend(d):
    """Same idea after removing a straight-line trend, so steady growth is not punished."""
    x = d[d.period.isin(COMPLETE) & d.sales.ge(MIN_QUARTER_SALES)].copy()
    x["t"] = x.period.map(COMPLETE.index)
    def f(g):
        if len(g) < MIN_QUARTERS: return np.nan
        res = g.price_m2 - np.polyval(np.polyfit(g.t, g.price_m2, 1), g.t)
        return np.sqrt((res ** 2).sum() / (len(g) - 2)) / g.price_m2.mean() * 100
    out = {k: f(g) for k, g in x.groupby(KEYS)}
    return pd.Series(out, dtype=float, index=pd.MultiIndex.from_tuples(out, names=KEYS), name="price_variation_detrended_pct")

def same_direction(d):
    """Did Q1 and Q2 each move the same way year on year?"""
    w = d[d.sales.ge(MIN_QUARTER_SALES)].pivot_table(index=KEYS, columns="period", values="price_m2").reindex(columns=COMPLETE)
    a, b = w["2025-Q1"] / w["2024-Q1"] - 1, w["2025-Q2"] / w["2024-Q2"] - 1
    return (np.sign(a) == np.sign(b)).where(a.notna() & b.notna()).rename("both_quarters_agree")

def pct_rank(s, high_is_good=True):
    """0 = worst eligible district, 100 = best."""
    r = s.rank(ascending=high_is_good, method="average")
    return (r - 1) / (len(s) - 1) * 100

def summarize(q):
    s = pooled(q, H1_2024, "h1_2024").join(pooled(q, H1_2025, "h1_2025"), how="outer").join(variation(q)).join(variation_without_trend(q)).join(same_direction(q)).reset_index()
    for c in ["sales_h1_2024", "sales_h1_2025"]: s[c] = s[c].fillna(0).astype(int)
    s["price_change_pct"] = (s.price_m2_h1_2025 / s.price_m2_h1_2024 - 1) * 100
    s["sales_change_pct"] = (s.sales_h1_2025 / s.sales_h1_2024.replace(0, np.nan) - 1) * 100
    s["size_change_pct"] = (s.avg_size_h1_2025 / s.avg_size_h1_2024 - 1) * 100
    s["enough_sales"] = s.sales_h1_2024.ge(MIN_SALES) & s.sales_h1_2025.ge(MIN_SALES)
    s["enough_data"] = s.enough_sales & s.price_variation_pct.notna()
    s["like_for_like"] = s.enough_sales & s.size_change_pct.abs().le(MAX_SIZE_CHANGE)
    return s

def average_rent(r, periods):
    """Average yearly rent per m2, weighted by contracts, and the number of contracts."""
    g = r[r.period.isin(periods)].assign(total=lambda x: x.rent_m2 * x.contracts).groupby("district_ar")[["total", "contracts"]].sum()
    return g.total / g.contracts, g.contracts

def add_rent(s, r):
    """Years of rent = sale price per m2 / yearly rent per m2, both for H1 2025. Apartments only. Lower means cheaper to buy than to rent."""
    s = s.copy(); apt = s.property_type.eq("Apartment"); rent, n = average_rent(r, H1_2025)
    s["rent_m2_h1_2025"], s["rent_contracts_h1_2025"] = s.district_ar.map(rent.where(n >= MIN_SALES)).where(apt), s.district_ar.map(n).where(apt)
    s["years_of_rent"] = s.price_m2_h1_2025 / s.rent_m2_h1_2025
    (then, a), (now, b) = average_rent(r, RENT_THEN), average_rent(r, RENT_NOW)
    s["rent_change_pct"] = s.district_ar.map(((now / then - 1) * 100).where((a >= MIN_SALES) & (b >= MIN_SALES))).where(apt)
    return s

def location_score(g):
    """Average of two 0-100 ranks: closeness to downtown and closeness to KAFD."""
    return (pct_rank(g.km_downtown, False) + pct_rank(g.km_kafd, False)) / 2

def parts(g):
    return pd.DataFrame({"location": location_score(g), "affordability": pct_rank(g.price_m2_h1_2025, False),
                         "activity": pct_rank(g.sales_h1_2025), "stability": pct_rank(g.price_variation_pct, False)})

def total(p, w): return sum(p[k] * v for k, v in w.items()).round(9)      # rounding keeps exact ties exact

def score(s):
    """Rank only districts with enough data that are within 15 km of downtown or KAFD."""
    s = s.copy(); s["ranked"] = s.enough_data & s.km_nearest.le(MAX_KM); out = []
    for _, g in s.groupby("property_type"):
        g = g.copy(); p = parts(g[g.ranked]); g[list(WEIGHTS)] = p
        g["value_score"] = total(p, WEIGHTS); order = g[g.ranked].sort_values(["value_score", "sales_h1_2025"], ascending=False).index      # ties: more sales first, as on the website
        g["value_rank"] = pd.Series(range(1, len(order) + 1), index=order, dtype=float)
        g["rank_without_location"] = total(parts(g[g.enough_data]), NO_LOCATION).rank(ascending=False, method="min")
        g["growth_rank"] = g.price_change_pct.where(g.like_for_like).rank(ascending=False, method="min")
        out.append(g)
    return pd.concat(out, ignore_index=True)

def sensitivity(s, trials=20000, top=10):      # 20,000, because with 2,000 Al Malqa could miss the 75% shortlist limit by chance
    """How often does each district stay in the top 10 when the weights, cutoff or location rule change?"""
    rng = np.random.default_rng(42); rows, sets = [], []
    for t, g in s[s.ranked].groupby("property_type"):
        X = g[list(WEIGHTS)].to_numpy(); W = rng.dirichlet([1] * len(WEIGHTS), trials)
        v = X @ W.T; inside = v >= np.sort(v, axis=0)[-top]      # at or above the 10th best score in each trial
        rows.append(g[["property_type", "district_en", "value_rank"]].assign(top10_share_pct=inside.mean(axis=1) * 100))
        base = set(g.nsmallest(top, "value_rank").district_en)
        def add(name, d, v):
            best = d.assign(v=np.round(v, 9)).sort_values(["v", "sales_h1_2025"], ascending=False).head(top).district_en.tolist()
            sets.append(dict(property_type=t, test=name, districts=len(d), top10_kept=len(base & set(best)), top10=", ".join(best)))
        for name, w in OTHER_WEIGHTS.items(): add(name, g, X @ np.array(w))
        add("No steady-price part", g, X @ np.array([w if k != "stability" else 0 for k, w in WEIGHTS.items()]))
        add("Trend removed from stability", g, total(parts(g).assign(stability=pct_rank(g.price_variation_detrended_pct, False)), WEIGHTS))
        add("Location = nearest of the two places", g, total(parts(g).assign(location=pct_rank(g.km_nearest, False)), WEIGHTS))
        add("Location = total distance to both", g, total(parts(g).assign(location=pct_rank(g.km_downtown + g.km_kafd, False)), WEIGHTS))
        full = s[s.property_type.eq(t) & s.enough_data & s.km_nearest.notna()]
        for cut in (12, 18, None):
            d = full[full.km_nearest.le(cut)] if cut else full
            add(f"Cutoff {cut} km" if cut else "No cutoff", d, total(parts(d), WEIGHTS))
        for name, hub in {"New Murabba instead of KAFD": NEW_MURABBA, "Distance to downtown only": DOWNTOWN}.items():
            d = place(full, hub); d = d[d.km_nearest.le(MAX_KM)]; add(name, d, total(parts(d), WEIGHTS))
        if g.years_of_rent.notna().all(): add("Price compared with rent instead of price", g, total(parts(g).assign(affordability=pct_rank(g.years_of_rent, False)), WEIGHTS))
    return pd.concat(rows, ignore_index=True), pd.DataFrame(sets)

def shortlist(s, sens):
    """The clear recommendations: high score, and not dependent on one set of weights. Apartments only."""
    share = sens[sens.property_type.eq("Apartment")].set_index("district_en").top10_share_pct
    return s.property_type.eq("Apartment") & s.value_rank.le(SHORTLIST_RANK) & s.district_en.map(share).ge(SHORTLIST_SHARE)

def rent_facts(s, city, q):
    """Do the fastest-rising districts also cost the most compared with rent?"""
    a = s[s.property_type.eq("Apartment") & s.like_for_like & s.years_of_rent.notna()].sort_values("price_change_pct", ascending=False)
    c = city.set_index("period"); h = c.loc[H1_2025]; rent = float((h.rent_m2 * h.contracts).sum() / h.contracts.sum())
    sold = q[q.property_type.eq("Apartment") & q.period.isin(H1_2025)]
    return dict(city_rent_m2=rent, rented_size_m2=float((h.avg_size_m2 * h.contracts).sum() / h.contracts.sum()), sold_size_m2=float(sold.total_area_m2.sum() / sold.sales.sum()), contracts_h1_2025=int(h.contracts.sum()), city_change_pct=float((c.rent_m2[RENT_NOW[0]] / c.rent_m2[RENT_THEN[0]] - 1) * 100),
                fastest10_years=float(a.years_of_rent.head(10).mean()), other_years=float(a.years_of_rent.iloc[10:].mean()), other_districts=len(a) - 10, other_change_pct=float(a.price_change_pct.iloc[10:].mean()),
                corr_growth_years=float(a.price_change_pct.rank().corr(a.years_of_rent.rank())))

def gap_pct(moj, rega): return (moj / rega - 1) * 100      # positive = MOJ is higher

def crosscheck():
    """2023 apartments: REGA's combined report vs individual MOJ deals."""
    q = pd.read_csv("data/raw/rega/quarter-report-SI.csv")
    q = q[q.city_ar.eq("الرياض") & q.yearnumber.eq(2023) & q.typecategoryar.eq("شقة") & q.Meter_Price_W_Avg_IQR.notna()].copy()
    q["key"] = norm_ar(q.district_ar)
    fix = pd.read_csv("data/reference/name_fixes.csv")
    q["key"] = q.key.replace(dict(zip(norm_ar(fix.name_in_file), norm_ar(fix.name_used))))
    q["pv"] = q.Meter_Price_W_Avg_IQR * q.deed_counts
    g = q.groupby("key")[["pv", "deed_counts"]].sum()
    rega = pd.DataFrame({"rega_sales": g.deed_counts, "rega_avg_price_m2": g.pv / g.deed_counts})
    m = pd.read_csv("data/clean/moj_apartments_2023.csv").groupby("key").agg(
        district_en=("district_en", "first"), moj_sales=("price", "size"), moj_median_price_m2=("price_m2", "median"),
        v=("price", "sum"), a=("area", "sum"))
    m["moj_avg_price_m2"] = m.v / m.a
    j = m.drop(columns=["v", "a"]).join(rega, how="inner").query("moj_sales >= 30 and rega_sales >= 30").reset_index(drop=True)
    j["difference_pct"] = gap_pct(j.moj_avg_price_m2, j.rega_avg_price_m2)
    return j.sort_values("rega_sales", ascending=False)

def citywide(q):
    g = q.groupby(["property_type", "period"])[["sales", "total_value_sar", "total_area_m2"]].sum().reset_index()
    g["price_m2"] = g.total_value_sar / g.total_area_m2
    return g

def mix_effect(s):
    """Price change with the 2024 mix held fixed: every district keeps its H1 2024 share of floor area."""
    out = {}
    for t, g in s[s.enough_sales].groupby("property_type"):
        w = g.sales_h1_2024 * g.avg_size_h1_2024
        out[t] = float(((g.price_m2_h1_2025 * w).sum() / (g.price_m2_h1_2024 * w).sum() - 1) * 100)
    return out

def same_districts(g):
    """Change in the plain average for only those districts that have enough sales, and how much of the market they cover."""
    e = g[g.enough_sales]; out = {}
    for y in ("2024", "2025"):
        area = e[f"sales_h1_{y}"] * e[f"avg_size_h1_{y}"]
        out[y] = (e[f"price_m2_h1_{y}"] * area).sum() / area.sum(); out["coverage_" + y] = float(e[f"sales_h1_{y}"].sum() / g[f"sales_h1_{y}"].sum() * 100)
    return dict(change=float((out["2025"] / out["2024"] - 1) * 100), coverage_2024=out["coverage_2024"], coverage_2025=out["coverage_2025"])

def main():
    q = pd.read_csv("data/clean/district_quarter.csv")
    s = score(add_rent(add_location(summarize(q)), pd.read_csv("data/clean/rent_quarter.csv")))
    sens, sets = sensitivity(s); s["shortlisted"] = shortlist(s, sens); s.to_csv("data/clean/district_summary.csv", index=False); sens.to_csv("reports/sensitivity.csv", index=False); sets.to_csv("reports/sensitivity_schemes.csv", index=False)
    x = crosscheck(); x.to_csv("reports/crosscheck_rega_moj.csv", index=False)
    c = citywide(q); c.to_csv("data/clean/citywide_quarter.csv", index=False)
    facts = {"crosscheck": {"districts": len(x), "median_abs_diff_pct": float(x.difference_pct.abs().median()),
              "max_abs_diff_pct": float(x.difference_pct.abs().max()), "correlation": float(x.moj_avg_price_m2.corr(x.rega_avg_price_m2))},
             "rent": rent_facts(s, pd.read_csv("data/clean/rent_city_quarter.csv"), q),
             "laban": {"within_1km_pct": same_place("لبن", "ظهرة لبن")}, "places": {"mosques": len(load_mosques())}}
    mix = mix_effect(s)
    for t, g in s.groupby("property_type"):
        a, b = (q[q.property_type.eq(t) & q.period.isin(p)] for p in (H1_2024, H1_2025))
        pa, pb = (z.total_value_sar.sum() / z.total_area_m2.sum() for z in (a, b)); e = g[g.enough_sales]; l = g[g.like_for_like]
        # share of sales in districts that were cheaper than the city average in H1 2024
        base = g.price_m2_h1_2024.fillna(g.price_m2_h1_2025)
        cheap = lambda col: float(g.loc[base < pa, col].sum() / g[col].sum() * 100)
        facts[t] = {"sales_h1_2024": int(a.sales.sum()), "sales_h1_2025": int(b.sales.sum()), "cheap_share_2024": cheap("sales_h1_2024"), "cheap_share_2025": cheap("sales_h1_2025"), "price_h1_2024": pa, "price_h1_2025": pb,
            "price_change_pct": (pb / pa - 1) * 100, "same_district_change_pct": mix[t], "plain_average_same_districts": same_districts(g), "districts_enough": int(len(e)), "districts_ranked": int(g.ranked.sum()),
            "median_district_change_pct": float(l.price_change_pct.median()), "districts_up": int((l.price_change_pct > 0).sum()), "districts_like_for_like": int(len(l)),
            "coverage_pct": float(e.sales_h1_2025.sum() / b.sales.sum() * 100), "median_variation_pct": float(g[g.ranked].price_variation_pct.median()),
            "corr_price_growth": float(l.price_m2_h1_2024.rank().corr(l.price_change_pct.rank()))}
    Path("reports/facts.json").write_text(json.dumps(facts, indent=1))

if __name__ == "__main__":
    main()
