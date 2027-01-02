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
| rent_m2_h1_2025, rent_contracts_h1_2025 | Average yearly rent per m² (SAR) weighted by contracts, and the number of contracts. Apartments only |
| years_of_rent | price_m2_h1_2025 ÷ rent_m2_h1_2025. Lower means cheaper to buy than to rent. Not part of the score |
| rent_change_pct | Change in average rent per m² from Q1 2025 to Q1 2026 |
| lat, lon, location_confidence | District center: the middle (median) of its mosques. "uncertain" means fewer than 5 mosques |
| km_downtown, km_kafd, km_nearest | Straight-line distance to Al Olaya, to KAFD (King Abdullah Financial District), and to the nearer one |
| km_metro | Straight-line distance to the nearest metro station. Not part of the score |
| area | Near both, near one, or too far (over 15 km from both) |
| ranked | enough_data, and within 15 km of downtown or KAFD. Needed for value_rank |
| location, affordability, activity, stability | 0 to 100 rank among ranked districts. 100 is best |
| value_score, value_rank | 40% location + 30% affordability + 15% activity + 15% stability |
| rank_without_location | Rank under the first version of the score (50% price, 25% sales, 25% stability) |
| growth_rank | 1 is the largest price increase |
| shortlisted | In the top five by score, and in the top ten in at least 75% of 20,000 random weightings. Apartments only |

## Other clean files
- **citywide_quarter.csv:** all cleaned district sales added together by quarter.
- **rent_quarter.csv, rent_city_quarter.csv:** apartment contracts, average yearly rent per m² and approximate home size by quarter, for each district and for the whole city (REGA, Q1 2025 to Q1 2026).
- **citywide_later.csv:** REGA's own city totals for Q4 2025 and Q1 2026. Context only, because these files have no districts and the cleaning rules can't be applied.
- **moj_apartments_2023.csv:** single apartment deals from MOJ, used only for the cross-check.
- **moj_deals_by_quarter.csv:** residential single-property deals in MOJ by quarter.
- **riyadh_housing.db:** SQLite version of the tables above, used by `sql/questions.sql`.

## data/reference
- **district_locations.csv:** district centers, the number of mosques behind each one, and distance to the metro.
- **metro_stations.csv:** station positions by line (Royal Commission for Riyadh City).
- **district_names.csv:** English names, this project's own transliterations.
- **name_fixes.csv:** district names that were merged or left for review.

`data/sources.tsv` lists every raw file with its publisher, dataset and fingerprint.
