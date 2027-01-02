# Decisions

| # | Decision | Why |
|---|---|---|
| 1 | Every raw file is downloaded from the National Open Data Platform (open.data.gov.sa) and checked against a saved SHA-256 fingerprint | These are the government originals, and the build stops if a file changes. The first version used copies one person had collected on GitHub. Compared with the originals, 18 of 21 were identical and the three 2025 files differed only in rounding |
| 2 | REGA rows are summaries: count contracts, never rows | One row can represent hundreds of sales |
| 3 | Price per m² is total value ÷ total area | REGA leaves its own average blank for 5 or fewer contracts; its average also appears trimmed |
| 4 | REGA 2025 rows for the same district and type are added together | Up to 3 rows each; they look like separate months (inference, not documented) |
| 5 | Exclude REGA 2025 Q3 from growth | It looks like about one month of data, not a quarter |
| 6 | Main comparison is H1 2024 vs H1 2025, apartments | Same season, complete periods, same definition |
| 7 | For houses, combine villa + duplex + floor | 2024 "villa" appears to include all three; comparing villa to villa would be wrong |
| 8 | MOJ property type is not used, except the "apartment" label in 2023 as a cross-check | Villas are almost absent from MOJ, so the "plot" label likely includes built houses |
| 9 | "Other" (أخرى) is not counted as a district | It is not a place |
| 10 | REGA is the main source, one property type at a time | MOJ property type is missing after 2023 Q3 and unreliable before it |
| 11 | Land is left out completely | It can't be compared with homes and a home buyer can't live in it |
| 12 | Remove price per m² outside SAR 500 to 40,000 | Includes entries such as 2 riyals for two villas. Only 19 sales removed |
| 13 | Remove rows with an impossible average size (apartment 40 to 400 m², house 80 to 1,500 m²) | Some "villa" rows average over 17,000 m², so they are probably plots or compounds |
| 14 | Remove rows where the calculated average differs from REGA's own by more than 1.5 times | A few extreme deals distort the total. 15 rows removed |
| 15 | "As Safa" and "Ash Shifa" spellings merged | One spelling appears only in 2024, the other only in 2025 |
| 16 | "Al Mansurah (Khanshalilah)" merged with "Al Mansurah" and marked uncertain | Same pattern, but the name in brackets may mean something. Unconfirmed; treated as uncertain |
| 17 | Value score: 40% location, 30% price, 15% sales, 15% stability. Replaces the first version (50% price, 25%, 25%) | The first version ignored location and picked cheap districts on the edge of the city. Growth is left out because it isn't a forecast |
| 18 | Growth ranking needs average size to change by 20% or less | Otherwise different kinds of homes are being compared |
| 19 | MOJ look-alike deals are kept | Same price, area and date can be real when a developer sells identical units. Each has its own reference number |
| 20 | English names are this project's own transliterations | REGA publishes district names in Arabic only |
| 21 | Report text is filled from the results by code | Stops numbers in the text drifting from the data |
| 22 | Location means two distances: to downtown (center of Al Olaya) and to KAFD, the King Abdullah Financial District. Each counts for half | A buyer may care about the traditional center and about the business hub of the north. Using only the nearer one, or only downtown, was tested too |
| 23 | Districts more than 15 km from both are not ranked for value | They don't answer the buyer's question. Cutoffs of 12 km, 18 km and none were tested. They still appear in growth and price figures |
| 24 | Straight-line distance between district centers | Driving times need a paid or live service. Roads and traffic can change the real order |
| 25 | A district's center is the middle (median) of the mosques the Ministry of Islamic Affairs lists in it. Saved in `data/reference/district_locations.csv` | Official, and mosques are where people live. I found no open government file of district boundaries. A median ignores the few mosques filed under the wrong district. Replaces OpenStreetMap, which had put Laban at its old village, 4.7 km away |
| 26 | A center based on fewer than 5 mosques is marked uncertain | One or two points can sit at the edge of a district. No ranked district is affected, but An Nada's center rests on exactly 5 |
| 27 | Shortlist rule: top five by score, and in the top ten in at least 75% of 20,000 random weightings. An Nada, Al Yasmin and Al Malqa are named first, and Laban is the choice on a smaller budget | The score alone depends on my weights. As Suwaidi scores second but left the top ten in 45% of the weightings. With only 2,000 weightings, Al Malqa (77%) could miss the limit by chance, so I use 20,000. Replaces an earlier rule that only looked at distance |
| 28 | The website is one static file in `docs/` | Free to host, loads fast and can't break like a server. Streamlit stays as the analyst's tool |
| 29 | On the website, downtown and KAFD have separate sliders, and the price limit hides districts without changing scores | Visitors can choose what location means to them, and the default still matches the report |
| 30 | Exact ties in the score are broken by number of sales | Al Arid and Ash Shifa tie for 22nd. Without a rule, the order depended on rounding noise |
| 31 | The fixed-mix figure (+14.7%) is always shown with the plain average for the same 45 districts (+6.0%) | The +4.5% city figure covers every district, so comparing it with 14.7% alone would not be fully fair |
| 32 | The fixed-mix figure is shown for apartments only | For apartments, other common formulas give 13.9% to 15.5%. For houses the answer changes sign with the formula |
| 33 | KAFD replaces New Murabba as the second hub | KAFD is open and has official coordinates (its metro station). I found no official coordinates for New Murabba, which is still being planned. New Murabba stays as a stress test: the same five districts lead either way |
| 34 | Laban and Dhahrat Laban are combined as Laban | REGA lists both, but 97% of Laban's mosques are within 1 km of one filed under Dhahrat Laban, and the Ministry of Justice uses one name for both. I checked the other nearby pairs of ranked districts and found no similar case |
| 35 | REGA rents are added as "years of rent" (sale price per m² ÷ yearly rent per m²), but kept out of the score | It shows whether a price is high for what the home earns. It is a rough guide: rented apartments average 112 m² and sold ones 143 m², buying costs are left out, and a price jump raises it on its own |
| 36 | Average rents are weighted by contracts, not by area | REGA publishes an average rent per m² and a number of contracts for each group, not the total area |
| 37 | Distance to the nearest metro station is shown but not scored | It is useful to a buyer, but adding it would count location twice |
| 38 | "No steady-price part" is one of the stress tests, and its result is reported next to the recommendation | An Nada had few sales in early 2024. Without this part it comes 4th instead of first, and readers should know that |
| 39 | Maps are drawn from the official coordinates and metro lines, with no street map behind them | Keeps every source official, and the dashboard works without an internet connection |
