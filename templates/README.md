# Riyadh Home Finder

**Which Riyadh districts offer the best value for apartment buyers, and where are prices rising fastest?** Built only from official government data.

### [Try the live website](https://faisal-alghusoon-stack.github.io/riyadh-home-finder/) (English and Arabic)

[![The website: set a budget and priorities, and districts re-rank on a map](reports/images/website.png)](https://faisal-alghusoon-stack.github.io/riyadh-home-finder/)

**Short answer:** start with **An Nada**, then **Al Yasmin** and **Al Malqa**. **Laban** is the choice on a smaller budget. Prices rose fastest in As Sahafah ({g1}), but from only {sahafah_s24} sales, and an apartment there now costs about {sahafah_years} years of rent. An Narjis ({narjis_change}) is the best-supported fast riser.

Also here: [one-page recommendation](reports/recommendation.pdf) · [five slides](reports/riyadh_homes_summary.pptx) · [SQL questions and answers](reports/sql_answers.md) · [decision log](DECISIONS.md)

## What I found
1. **The city average hides most of the price rise.** It rose {apt_change} from H1 2024 to H1 2025 (H1 is January to June). In the {apt_like} districts with enough sales, the plain average rose {plain}, and {apt_same} with the 2024 mix of those districts held fixed. Cheaper districts made up {cheap25} of sales, up from {cheap24}, which held the average down.
2. **The fastest risers cost the most compared with rent.** The ten districts where prices rose fastest cost {fast_years} years of rent on average, against {slow_years} in the other {n_other}. Part of this is arithmetic, because a price jump raises the number on its own.
3. **Location changes the answer.** The first ranking picked Ad Dar Al Baida, Tuwaiq and Badr, which are all more than 15 km from both downtown and KAFD, the financial district in the north. After adding a 15 km limit and a location score, An Nada went from {nada_rank0}th of {n_data} districts to first of {n_ranked}.

## Key decisions
I set the question and the rules, such as never comparing land with apartments. I rejected the first ranking because the districts were too far out, which is why location is in the score. I also wanted every source to be official, so all the data was replaced with government originals.

## Data: all official
All {n_files} files come from the [National Open Data Platform](https://open.data.gov.sa/en), and `build.py` checks each one against a saved fingerprint (SHA-256).

| What | Publisher | Used for |
|---|---|---|
| Sales, Q1 2024 to Q1 2026, and a 2018 to 2023 report | [Real Estate General Authority (REGA)](https://rega.gov.sa/en/open-data/lates-open-data/) | Prices, growth and number of sales |
| Rents, Q1 2025 to Q1 2026 | Real Estate General Authority (REGA) | Years of rent, {rent_contracts} contracts in H1 2025 |
| Single deals, 2023 to 2025 | [Ministry of Justice (MOJ)](https://open.data.gov.sa/en/datasets/view/ed818df9-71ec-4cd7-99ea-8613405e9684) | Cross-check of REGA prices |
| {mosques} mosque locations | [Ministry of Islamic Affairs](https://open.data.gov.sa/en/datasets/view/7933954d-7fe8-422c-b6b9-f45684086123) | District centers |
| Metro stations | [Royal Commission for Riyadh City](https://open.data.gov.sa/en/datasets/view/a35a3df9-57d5-4a2f-af05-2b196e6c88d7) | KAFD's position and distance to the metro |

The first version used copies of the sales files that one person had collected on GitHub. Compared with the originals, 18 of 21 were identical and three differed only in rounding, so no finding changed because of it.

## Method
| Step | What was done |
|---|---|
| Quality test | Checked completeness, sales per district, district names and property type before any analysis |
| Main source | REGA summaries. MOJ deals are used only as a cross-check |
| Property types | Apartments and houses are always separate. Land is excluded because it is priced per meter of plot |
| Price | Total value ÷ total area. These are area-weighted averages, **not medians** |
| Growth | H1 2024 vs H1 2025, with at least 30 sales in each and similar home sizes |
| Value score | 40% location, 30% low price, 15% many sales, 15% steady price, each from 0 to 100 |
| Location | Straight-line distance to downtown (Al Olaya) and to KAFD, half each. Districts over 15 km from both are not ranked |
| Shortlist | Top five by score, and in the top ten in at least 75% of 20,000 random weightings |
| Stress test | {n_tests} other rules. An Nada stayed in the top ten in all of them and came first in {firsts}. Between {min_kept} and {max_kept} of the top ten stayed each time |
| Cross-check | For 2023 apartments, MOJ and REGA prices differed by a typical {x_med} across {x_n} districts, with MOJ usually slightly lower. The largest gap was {x_max} |

Details: [data dictionary](data/DATA_DICTIONARY.md) and [cleaning log](reports/cleaning_log.csv).

## Limitations
- **Old district prices:** they end in mid-2025, because REGA's later files have no districts. Q3 2025 looks incomplete, so it is left out of growth (my inference, not documented by REGA). Rents run to Q1 2026.
- **Averages only:** REGA gives district totals, so medians and individual prices are unknown. Building age and quality are not measured.
- **An Nada's lead is not certain:** it had only {nada_s24} sales in H1 2024. Without the steady-price part of the score it comes {nosteady}.
- **Close scores:** second to fifth place are within three points.
- **Years of rent is a rough guide:** rented apartments average {rented_size} m² and sold ones {sold_size} m², and buying costs are not included.
- **The score favors slow risers:** fast price growth also lowers the steady-price score.
- **Coverage:** the {apt_like} districts hold {cov24} of H1 2024 apartment sales and {cov25} of H1 2025.
- **Judgments:** the 40% weight, the 15 km limit and KAFD as the second hub are choices someone could argue with.
- **District centers** are the middle of each district's mosques, because I found no open government file of district boundaries.
- **Houses** combine villas, duplexes and floors because REGA changed its labels in 2025, so those results are less certain.
- One year of change is not a trend or a forecast, and this is not investment advice.

## Run it yourself
Needs Python 3.9 to 3.12. Tested with 3.9 on macOS (Apple silicon).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/build.py
.venv/bin/streamlit run app/dashboard.py
```

`build.py` downloads about 87 MB of government files, checks every one, then rebuilds everything. Run the tests with `.venv/bin/python -m pytest tests`. The website is one static file, `docs/index.html`.

<details><summary>Screenshots of the analyst dashboard (Streamlit)</summary>

![Dashboard, apartments](reports/images/dashboard.png)

![Dashboard comparing two districts](reports/images/dashboard_growth.png)
</details>

**Folders:** `data/` raw, reference and clean data · `src/` pipeline · `sql/` questions · `app/` dashboard · `docs/` website · `templates/` report and website text · `reports/` results · `tests/` checks

## Licenses
- **Data:** [KSA Open Data License](https://open.data.gov.sa/en/overview/policies-and-regulations/open-data-license). Credit goes to the publishers in the table above. See [DATA_LICENSE.md](DATA_LICENSE.md).
- **Code:** [MIT License](LICENSE). It covers the code only.
- The cleaned data and results are calculated by this project. They are not official government figures, and the project is not affiliated with any of these publishers.
