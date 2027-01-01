# Decisions

| # | Decision | Why |
|---|---|---|
| 1 | Raw files pinned to one source commit and checksum-verified | The source repository has replaced files before |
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
| 22 | Location means two distances: to downtown (center of Al Olaya) and to the growth side (New Murabba site). Each counts for half | A buyer may care about today's center and about where the city is heading. Using only the nearer one was tested too |
| 23 | Districts more than 15 km from both are not ranked for value | They don't answer the buyer's question. Cutoffs of 12 km, 18 km and none were tested. They still appear in growth and price figures |
| 24 | Straight-line distance between district centers | Driving times need a paid or live service. Roads and traffic can change the real order |
| 25 | Locations come from OpenStreetMap and are saved in `data/reference/district_locations.csv` | Free with attribution, and the saved copy keeps results repeatable |
| 26 | Laban and Ash Shuhada locations marked uncertain; Al Bayan left out | OpenStreetMap labels Laban's point as the old village, lists Ash Shuhada only as a park, and has no Al Bayan. Unconfirmed; treated as uncertain |
| 27 | The shortlist is the two highest scorers within 15 km of **both** downtown and New Murabba: An Nada and Al Malqa. Laban is the budget choice | The score allows a district near either point, so Laban (20 km from New Murabba) can rank first on price. Al Malqa is named first because its evidence is stronger: 591 and 305 sales, against 52 and 152 for An Nada |
| 28 | The website is one static file in `docs/` | Free to host, loads fast and can't break like a server. Streamlit stays as the analyst's tool |
| 29 | On the website, downtown and New Murabba have separate sliders, and the price limit hides districts without changing scores | Visitors can choose what location means to them, and the default still matches the report |
| 30 | Exact ties in the score are broken by number of sales | Al Arid and Ar Rawdah tie for 10th, and As Suwaidi and Hittin for 6th. Without a rule, the order depended on rounding noise |
| 31 | The fixed-mix figure (+14.6%) is always shown with its coverage and the plain average for the same 46 districts (+6.0%) | The +4.5% city figure covers every district, so comparing it with 14.6% alone would not be fully fair |
| 32 | The fixed-mix figure is shown for apartments only | For apartments, other index formulas give 15.1% to 15.5%. For houses the answer changes sign with the formula |
