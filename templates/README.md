# Riyadh home prices: where is the best value?

**Question:** Which Riyadh districts offer the best value for home buyers, and where are prices rising fastest?

**Answer:** For apartments, **Ad Dar Al Baida, Tuwaiq and Badr** scored best on price, activity and stability in H1 2025. Prices rose fastest in **As Sahafah ({g1}), Al Muhammadiyah ({g2}) and Mughrizat ({g3})**, all from small numbers of sales. An Narjis ({narjis}) is the best-supported fast riser.

![Dashboard, apartments](reports/images/dashboard.png)

![Dashboard comparing two districts, ranked by price growth](reports/images/dashboard_growth.png)

## Main findings
1. **Prices rose almost everywhere.** {apt_up} of {apt_like} districts became more expensive between H1 2024 and H1 2025. The three lead districts rose by 9% to 12%, close to the middle district.
2. **The city average hides most of the rise.** It rose {apt_change}, but {apt_same} with the 2024 mix of districts held fixed. Sales moved to cheaper districts ({cheap24} to {cheap25} of sales).
3. **Value and growth rarely overlap.** Only Ukaz is in the top 10 for both.

## Method
| Step | What was done |
|---|---|
| Quality test | Checked completeness, sales per district, district names and property type before any analysis |
| Main source | REGA, which has property type. Ministry of Justice (MOJ) data is used only as a cross-check |
| Property types | Apartments and houses are always separate. Land is excluded because it is priced per meter of plot |
| Price | Total value ÷ total area. These are area-weighted averages, **not medians** |
| Growth | H1 2024 vs H1 2025, the same season in both years |
| Rankings | At least 30 sales in both half-years. Growth also needs average home size to change by 20% or less |
| Value score | 50% low price, 25% many sales, 25% steady price, each ranked from 0 to 100 |
| Weight test | 2,000 random weightings and 5 alternatives. At least {min_kept} of the top 10 apartment districts stayed each time among the 5 alternatives |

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
- Location, services, building age and quality are not in the data.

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
`data/` raw, reference and clean data · `src/` pipeline · `sql/` business questions · `app/` dashboard · `templates/` report text · `reports/` results · `tests/` checks

## Data and attribution
- **Real Estate General Authority (REGA)** and **Ministry of Justice (MOJ)**, Kingdom of Saudi Arabia, published under the [KSA Open Data License](https://open.data.gov.sa/en/pages/policies/license).
- Files collected by [civillizard/Saudi-Real-Estate-Data](https://github.com/civillizard/Saudi-Real-Estate-Data), pinned to commit `{commit}`.
- Raw files are unmodified. Everything in `data/clean` and `reports` is this project's own derived work, not official government data.

Not affiliated with REGA or MOJ, and not investment advice.
