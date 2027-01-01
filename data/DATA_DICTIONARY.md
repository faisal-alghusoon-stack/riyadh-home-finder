# Data dictionary

All prices are in Saudi riyals (SAR). "H1" is January to June.

## data/clean/district_quarter.csv
One row per property type, district and quarter (REGA).

| Column | Meaning |
|---|---|
| property_type | Apartment, or House (villa + duplex + floor) |
| district_ar, district_en | District name. English names are this project's own transliterations |
| period | Quarter, such as 2024-Q1 |
| sales | Number of sales contracts (REGA counts deeds) |
| total_value_sar, total_area_m2 | Totals for those sales |
| price_m2 | total_value_sar ÷ total_area_m2. An area-weighted average, not a median |
| avg_size_m2 | total_area_m2 ÷ sales |
| complete_quarter | 0 for 2025-Q3, which appears to be partial |
| enough_sales | 1 if the quarter has 30 or more sales |

## data/clean/district_summary.csv
One row per property type and district.

| Column | Meaning |
|---|---|
| sales_, price_m2_, avg_size_ + h1_2024 / h1_2025 | Same measures for each half-year |
| price_change_pct, sales_change_pct, size_change_pct | Change from H1 2024 to H1 2025, in percent |
| price_variation_pct | Standard deviation of quarterly price ÷ its mean, Q1 2024 to Q2 2025. Needs 4 quarters with 10+ sales. Lower is steadier |
| price_variation_detrended_pct | The same after removing a straight-line trend |
| both_quarters_agree | Whether Q1 and Q2 both moved in the same direction year on year |
| enough_sales | 30+ sales in both half-years |
| like_for_like | enough_sales, and average size changed by 20% or less. Needed for growth_rank |
| enough_data | enough_sales, and price variation is available |
| lat, lon, location_confidence | District center from OpenStreetMap, and how sure the match is |
| km_downtown, km_growth, km_nearest | Straight-line distance to Al Olaya, to New Murabba, and to the nearer one |
| area | Near both, near one, or too far (over 15 km from both) |
| ranked | enough_data, and within 15 km of downtown or New Murabba. Needed for value_rank |
| location, affordability, activity, stability | 0 to 100 rank among ranked districts. 100 is best |
| value_score, value_rank | 40% location + 30% affordability + 15% activity + 15% stability |
| rank_without_location | Rank under the first version of the score (50% price, 25% sales, 25% stability) |
| growth_rank | 1 is the largest price increase |

## Other clean files
- **citywide_quarter.csv:** all cleaned district sales added together by quarter.
- **citywide_later.csv:** REGA's own city totals for Q4 2025 and Q1 2026. Context only, because these files have no districts and the cleaning rules can't be applied.
- **moj_apartments_2023.csv:** single apartment deals from MOJ, used only for the cross-check.
- **moj_deals_by_quarter.csv:** residential single-property deals in MOJ by quarter.
- **riyadh_housing.db:** SQLite version of the tables above, used by `sql/questions.sql`.

District locations and their confidence are in `data/reference/district_locations.csv` (© OpenStreetMap contributors, ODbL).

District names changed or left for review are in `data/reference/name_fixes.csv`.
