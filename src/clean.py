"""Phase 2: clean REGA sales (main source), REGA rents and MOJ sales (cross-check only). Every removal is logged."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
from load_raw import load_rega, load_moj, load_rent, norm_ar

HOME_TYPES = {"شقة": "Apartment", "فيلا": "House", "دوبلكس": "House", "دور": "House"}
PRICE_LIMITS = (500, 40000)                                # SAR per m2
SIZE_LIMITS = {"Apartment": (40, 400), "House": (80, 1500)}  # average m2 per contract
AVG_TOLERANCE = 1.5     # our average may differ from REGA's published one by at most this factor
OTHER_KEY = "اخري"
REF = Path("data/reference")

class Log:
    def __init__(self): self.rows = []
    def drop(self, d, bad, source, rule, count=None):
        bad = bad.fillna(False).astype(bool)
        self.rows.append(dict(source=source, rule=rule, rows_removed=int(bad.sum()),
            sales_removed=int(d.loc[bad, count].sum()) if count else int(bad.sum()), rows_left=int((~bad).sum())))
        return d[~bad].copy()

def fix_names(d, source):
    fixes = pd.read_csv(REF / "name_fixes.csv").query("source == @source")
    d["key"] = norm_ar(d.district)
    d["key"] = d["key"].replace(dict(zip(norm_ar(fixes.name_in_file), norm_ar(fixes.name_used))))
    names = pd.read_csv(REF / "district_names.csv")
    names["key"] = norm_ar(names.district_ar)
    assert names.key.is_unique, "two reference names share a key"
    return d.drop(columns="district").merge(names, on="key", how="left")

def bad_price(d): return ~d.price_m2.between(*PRICE_LIMITS)
def bad_size(d):
    lo, hi = d.property_type.map(lambda t: SIZE_LIMITS[t][0]), d.property_type.map(lambda t: SIZE_LIMITS[t][1])
    return ~((d.area / d.n) >= lo) | ~((d.area / d.n) <= hi)
def contradicts_rega(d):
    ratio = d.price_m2 / d.avg_ppm
    return d.avg_ppm.notna() & ~ratio.between(1 / AVG_TOLERANCE, AVG_TOLERANCE)

def clean_rega(log):
    d = load_rega()
    d = log.drop(d, d.city.ne("الرياض"), "REGA", "Outside Riyadh city", "n")
    city = d[d.district.isna()].copy()
    d = log.drop(d, d.district.isna(), "REGA", "No district (Q4 2025 and Q1 2026 citywide summaries, saved separately)", "n")
    d = log.drop(d, ~d.ptype.isin(HOME_TYPES), "REGA", "Not a home: land, buildings, other", "n")
    d = fix_names(d, "REGA")
    d = log.drop(d, d.key.eq(OTHER_KEY), "REGA", "District recorded as 'Other'", "n")
    d = log.drop(d, d.duplicated(), "REGA", "Exact duplicate row", "n")
    d["property_type"] = d.ptype.map(HOME_TYPES)
    d["price_m2"] = d.value / d.area
    d = log.drop(d, bad_price(d), "REGA", "Price per m2 outside 500-40,000 SAR", "n")
    d = log.drop(d, bad_size(d), "REGA", "Average size impossible for a home (apartment 40-400 m2, house 80-1,500 m2)", "n")
    d = log.drop(d, contradicts_rega(d), "REGA", "Average differs from REGA's own by more than 1.5x", "n")
    assert d.district_en.notna().all(), d[d.district_en.isna()].key.unique()
    q = d.groupby(["property_type", "district_ar", "district_en", "period"], as_index=False)[["n", "value", "area"]].sum()
    q = q.rename(columns={"n": "sales", "value": "total_value_sar", "area": "total_area_m2"})
    q["price_m2"] = q.total_value_sar / q.total_area_m2
    q["avg_size_m2"] = q.total_area_m2 / q.sales
    q["complete_quarter"] = q.period.ne("2025-Q3").astype(int)
    q["enough_sales"] = q.sales.ge(30).astype(int)
    city = city[city.ptype.isin(HOME_TYPES)].assign(property_type=lambda x: x.ptype.map(HOME_TYPES))
    city = city.groupby(["property_type", "period"], as_index=False)[["n", "value", "area"]].sum()
    city["price_m2"] = city.value / city.area
    return q, city.rename(columns={"n": "sales", "value": "total_value_sar", "area": "total_area_m2"})

def clean_moj(log):
    d = load_moj()
    d = log.drop(d, d.city.ne("الرياض"), "MOJ", "Outside Riyadh city")
    # 2023 Q1 files many apartments under a non-residential class, so the apartment label wins.
    d = log.drop(d, d.pclass.ne("سكني") & ~d.ptype.eq("شقة").fillna(False), "MOJ", "Not residential and not labelled apartment")
    d = log.drop(d, d.n_props.ne(1), "MOJ", "More than one property in the deal")
    d = log.drop(d, d.duplicated(["period", "ref"]), "MOJ", "Repeated reference number in the same quarter")
    d = log.drop(d, d.price.le(0) | d.area.le(0) | d.price.isna() | d.area.isna(), "MOJ", "Missing or zero price or area")
    d["price_m2"] = d.price / d.area
    quarterly = d.groupby("period").agg(deals=("ref", "size")).reset_index()
    d = log.drop(d, d.ptype.ne("شقة").fillna(True), "MOJ", "Not labelled apartment (label exists only in 2023 Q1-Q3)")
    d["property_type"], d["n"] = "Apartment", 1
    d = log.drop(d, bad_price(d), "MOJ", "Price per m2 outside 500-40,000 SAR")
    d = log.drop(d, bad_size(d), "MOJ", "Apartment size outside 40-400 m2")
    d = fix_names(d, "MOJ")
    return d[["period", "date", "ref", "key", "district_ar", "district_en", "price", "area", "price_m2"]], quarterly

def clean_rent(log):
    """Yearly apartment rents. Each row is a summary of many contracts, so averages are weighted by contracts."""
    d = load_rent()
    d = log.drop(d, d.city.ne("الرياض"), "REGA rents", "Outside Riyadh city", "n")
    d = log.drop(d, d.ptype.ne("شقة"), "REGA rents", "Not an apartment", "n")
    d = log.drop(d, d[["district", "n", "rent_m2"]].isna().any(axis=1), "REGA rents", "Missing district, rent or number of contracts", "n")
    d["total"], d["area"] = d.n * d.rent_m2, d.n * d.rent / d.rent_m2      # area is approximate: average rent / average rent per m2
    d = fix_names(d, "REGA")
    def average(g): return g[["n", "total", "area"]].sum().assign(rent_m2=lambda x: x.total / x.n, avg_size_m2=lambda x: x.area / x.n).drop(columns=["total", "area"]).rename(columns={"n": "contracts"}).reset_index()
    city = average(d.groupby("period"))
    d = log.drop(d, d.district_en.isna(), "REGA rents", "District has no home sales in this project (still counted in the city average)", "n")
    return average(d.groupby(["district_ar", "district_en", "period"])), city

def main():
    log = Log()
    q, city = clean_rega(log)
    moj, mq = clean_moj(log)
    rent, rent_city = clean_rent(log)
    Path("data/clean").mkdir(exist_ok=True)
    q.to_csv("data/clean/district_quarter.csv", index=False)
    city.to_csv("data/clean/citywide_later.csv", index=False)
    moj.to_csv("data/clean/moj_apartments_2023.csv", index=False)
    mq.to_csv("data/clean/moj_deals_by_quarter.csv", index=False)
    rent.to_csv("data/clean/rent_quarter.csv", index=False)
    rent_city.to_csv("data/clean/rent_city_quarter.csv", index=False)
    log = pd.DataFrame(log.rows); log.to_csv("reports/cleaning_log.csv", index=False)
    print(log.to_string(index=False)); print(q.groupby(["property_type", "period"]).sales.sum().unstack())

if __name__ == "__main__":
    main()
