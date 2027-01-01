# Riyadh home prices: where is the best value?

**Question:** Which Riyadh districts offer the best value for home buyers, and where are prices rising fastest?

**Answer:** For apartments, **An Nada and Al Malqa** offer the best mix of location, price, activity and stability near Riyadh's growth side. **Laban** scores highest overall and is the budget choice, but it is on the west side. Prices rose fastest in **As Sahafah ({g1}), Al Muhammadiyah ({g2}) and Mughrizat ({g3})**, all from small numbers of sales. An Narjis ({narjis}) is the best-supported fast riser.

![Interactive website: set priorities and the districts re-rank](reports/images/website.png)

**Try it live: [faisal-alghusoon-stack.github.io/riyadh-home-finder](https://faisal-alghusoon-stack.github.io/riyadh-home-finder/)**

You can also open `docs/index.html` in any browser. Set a budget and priorities, compare two districts, and switch between English and Arabic. It is one file and needs no server.

![Dashboard, apartments](reports/images/dashboard.png)

![Dashboard comparing two districts, ranked by price growth](reports/images/dashboard_growth.png)

## Main findings
1. **Location changes the answer.** Without it, the top three were Ad Dar Al Baida, Tuwaiq and Badr. All are more than 15 km from both downtown and the growth side. With location at 40%, An Nada moved from {nada_rank0}th to 2nd and Al Malqa from {malqa_rank0}th to 3rd.
2. **Prices rose almost everywhere.** {apt_up} of {apt_like} districts became more expensive between H1 2024 and H1 2025.
3. **The city average hides most of the rise.** It rose {apt_change}, but {apt_same} with the 2024 mix of districts held fixed. Sales moved to cheaper districts ({cheap24} to {cheap25} of sales).
4. **Value and growth do not overlap.** No district is in the top 10 for both.

## Method
| Step | What was done |
|---|---|
| Quality test | Checked completeness, sales per district, district names and property type before any analysis |
| Main source | REGA, which has property type. Ministry of Justice (MOJ) data is used only as a cross-check |
| Property types | Apartments and houses are always separate. Land is excluded because it is priced per meter of plot |
| Price | Total value ÷ total area. These are area-weighted averages, **not medians** |
| Growth | H1 2024 vs H1 2025, the same season in both years |
| Rankings | At least 30 sales in both half-years. Growth also needs average home size to change by 20% or less |
| Location | Straight-line distance to downtown (center of Al Olaya) and to the growth side (New Murabba site). Each counts for half |
| Who is ranked | Districts within 15 km of at least one of those points: {n_ranked} of the {n_data} with enough data |
| Value score | 40% location, 30% low price, 15% many sales, 15% steady price, each from 0 to 100 |
| Stress test | 2,000 random weightings and {n_tests} alternative rules (weights, cutoff, location formula). Between {min_kept} and {max_kept} of the top 10 apartment districts stayed in each alternative |

See [DECISIONS.md](DECISIONS.md), the [data dictionary](data/DATA_DICTIONARY.md), the [cleaning log](reports/cleaning_log.csv) and the [SQL answers](reports/sql_answers.md).

## Cross-check between sources
For 2023 apartments, MOJ and REGA average prices were compared in {x_n} districts. The typical gap was {x_med}, {x_10} districts were within 10%, and the largest gap was {x_max}. This uses REGA's earlier combined report, so it supports the source in general, not the 2025 figures directly.

## Limitations
- District data ends in mid-2025. REGA's Q4 2025 and Q1 2026 files have no districts.
- Q3 2025 looks like about one month of sales, so it is left out of growth. This is inferred, not documented by REGA.
- One year of change is not a long-term trend or a forecast.
- REGA gives district totals, so medians and the spread of individual prices are unknown.
- Steady price growth also lowers the stability score. Removing the trend keeps {detrend_kept} of the top 10 apartment districts.
- "Houses" combine villas, duplexes and floors because REGA changed its labels in 2025. House results are less certain.
- Distances are straight lines between district centers, not driving time. Large districts such as An Narjis cover several kilometers.
- The 40% weight, the 15 km limit and New Murabba as the growth point are judgments. The top three stay near the top in most tests, but the lower half of the top ten changes.
- Al Bayan has no location in OpenStreetMap, so it is not ranked. Laban and Ash Shuhada have uncertain points.
- Services, building age and quality are not in the data.

## Run it
Needs Python 3.9 or later. Tested on macOS with Apple silicon.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/build.py
.venv/bin/streamlit run app/dashboard.py
```

`build.py` downloads about 85 MB of raw data if it is missing, checks every file, then rebuilds everything. Run the tests with `.venv/bin/python -m pytest tests`.

## Project layout
`data/` raw, reference and clean data · `src/` pipeline · `sql/` business questions · `app/` dashboard · `docs/` interactive website · `templates/` report and website text · `reports/` results · `tests/` checks

## Data and attribution
- **Real Estate General Authority (REGA)** and **Ministry of Justice (MOJ)**, Kingdom of Saudi Arabia, published under the [KSA Open Data License](https://open.data.gov.sa/en/pages/policies/license).
- Files collected by [civillizard/Saudi-Real-Estate-Data](https://github.com/civillizard/Saudi-Real-Estate-Data), pinned to commit `{commit}`.
- **District locations:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License (ODbL). Saved in `data/reference/district_locations.csv`, which stays under the same license. The build uses this saved copy, because OpenStreetMap changes over time.
- Raw files are unmodified. Everything in `data/clean` and `reports` is this project's own derived work, not official government data.

Not affiliated with REGA or MOJ, and not investment advice.
