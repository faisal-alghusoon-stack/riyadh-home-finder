"""One tidy CSV for Tableau Public: one row per district, property type and quarter."""
import pandas as pd
def main():
    q, s = pd.read_csv("data/clean/district_quarter.csv"), pd.read_csv("data/clean/district_summary.csv")
    keep = ["property_type", "district_ar", "price_m2_h1_2024", "price_m2_h1_2025", "price_change_pct", "price_variation_pct",
            "rent_m2_h1_2025", "years_of_rent", "rent_change_pct", "lat", "lon", "km_downtown", "km_kafd", "km_metro", "area", "location_confidence", "ranked", "value_score", "value_rank", "shortlisted", "growth_rank", "enough_sales", "like_for_like"]
    q = q.rename(columns={"enough_sales": "quarter_30plus_sales"}).merge(s[keep], on=["property_type", "district_ar"], how="left", validate="m:1")
    q["quarter_start"] = pd.PeriodIndex(q.period.str.replace("-", ""), freq="Q").start_time.date
    q["city"], q["country"] = "Riyadh", "Saudi Arabia"
    q.to_csv("reports/tableau_riyadh_homes.csv", index=False, encoding="utf-8-sig")
if __name__ == "__main__": main()
