# Riyadh Home Finder

**Which Riyadh districts offer the best value for apartment buyers, and where are prices rising fastest?**

### [Try the live website](https://faisal-alghusoon-stack.github.io/riyadh-home-finder/) (English and Arabic)

[![The website: set a budget and priorities, and districts re-rank on a map](reports/images/website.png)](https://faisal-alghusoon-stack.github.io/riyadh-home-finder/)

**Short answer:** start with **Al Malqa and An Nada**, the highest scorers within 15 km of both downtown and the New Murabba development. **Laban** is the budget choice. Prices rose fastest in As Sahafah ({g1}), but from only {sahafah_n} sales. An Narjis ({narjis}) is the best-supported fast riser.

Also here: [one-page recommendation](reports/recommendation.pdf) · [five slides](reports/riyadh_homes_summary.pptx) · [SQL questions and answers](reports/sql_answers.md) · [decision log](DECISIONS.md)

## What I found
1. **The city average hides most of the price rise.** It rose {apt_change} from H1 2024 to H1 2025 (H1 is January to June). In the {apt_like} districts with enough sales, the plain average rose {plain46}, and {apt_same} with the 2024 mix of those districts held fixed. Cheaper districts made up {cheap25} of sales, up from {cheap24}, which held the average down.
2. **Prices rose in {apt_up} of those {apt_like} districts.**
3. **Location changes the answer.** The first ranking picked Ad Dar Al Baida, Tuwaiq and Badr, which are all more than 15 km from both downtown and New Murabba. After adding a 15 km limit and a location score, An Nada went from {nada_rank0}th of {n_data} districts to 2nd of {n_ranked}.

## How it was made
I set the question and the rules, such as never comparing land with apartments. I also rejected the first ranking because the districts were too far out, which is why location is in the score.

## Method
| Step | What was done |
|---|---|
| Quality test | Checked completeness, sales per district, district names and property type before any analysis |
| Main source | Real Estate General Authority (REGA) summaries. Ministry of Justice (MOJ) deals are used only as a cross-check |
| Property types | Apartments and houses are always separate. Land is excluded because it is priced per meter of plot |
| Price | Total value ÷ total area. These are area-weighted averages, **not medians** |
| Growth | H1 2024 vs H1 2025, with at least 30 sales in each and similar home sizes |
| Value score | 40% location, 30% low price, 15% many sales, 15% steady price, each from 0 to 100 |
| Location | Straight-line distance to downtown (Al Olaya) and to New Murabba, half each. Districts over 15 km from both are not ranked |
| Stress test | 2,000 random weightings and {n_tests} alternative rules. Between {min_kept} and {max_kept} of the top 10 stayed in each alternative |
| Cross-check | For 2023 apartments, MOJ and REGA prices differed by a typical {x_med} across {x_n} districts, with MOJ usually slightly lower. The largest gap was {x_max} |

Details: [data dictionary](data/DATA_DICTIONARY.md) and [cleaning log](reports/cleaning_log.csv).

## Limitations
- **Old data:** district data ends in mid-2025. REGA's later files have no districts. Q3 2025 looks incomplete, so it is left out of growth (my inference, not documented by REGA).
- **Averages only:** REGA gives district totals, so medians and individual prices are unknown. Building age and quality are not measured.
- **Close scores:** second to fifth place are nearly tied. Laban is the most stable result.
- **Small samples:** An Nada had only {nada_s24} sales in H1 2024, so its price change and steady-price score are uncertain.
- **The score favors slow risers:** fast price growth also lowers the steady-price score.
- **Coverage:** the {apt_like} districts hold {cov24} of H1 2024 apartment sales and {cov25} of H1 2025.
- **Judgments:** the 40% weight, the 15 km limit and New Murabba as the growth point are choices someone could argue with.
- **Uncertain locations:** Laban, Ash Shuhada and An Nahdah. Al Bayan could not be located, so it is not ranked.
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

`build.py` downloads about 85 MB of raw data, checks every file, then rebuilds everything. Run the tests with `.venv/bin/python -m pytest tests`. The website is one static file, `docs/index.html`.

<details><summary>Screenshots of the analyst dashboard (Streamlit)</summary>

![Dashboard, apartments](reports/images/dashboard.png)

![Dashboard comparing two districts](reports/images/dashboard_growth.png)
</details>

**Folders:** `data/` raw, reference and clean data · `src/` pipeline · `sql/` questions · `app/` dashboard · `docs/` website · `templates/` report and website text · `reports/` results · `tests/` checks

## Data, licenses and attribution
- **Sales data:** Real Estate General Authority and Ministry of Justice, Kingdom of Saudi Arabia, under the [KSA Open Data License](https://open.data.gov.sa/en/pages/policies/license). Files collected by [civillizard/Saudi-Real-Estate-Data](https://github.com/civillizard/Saudi-Real-Estate-Data), pinned to commit `{commit}`.
- **District locations:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License (ODbL). The locations, and the distances calculated from them, stay under that license.
- **Code:** [MIT License](LICENSE). It covers the code only. [DATA_LICENSE.md](DATA_LICENSE.md) lists the terms for each data file.
- The cleaned data and results are calculated by this project. They are not official government figures, and the project is not affiliated with REGA or MOJ.
