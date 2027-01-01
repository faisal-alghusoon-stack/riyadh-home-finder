# Decisions

| # | Decision | Why |
|---|---|---|
| 1 | Raw files pinned to one source commit and checksum-verified | The source repository has replaced files before |
| 2 | REGA rows are summaries: count contracts, never rows | One row can represent hundreds of sales |
| 3 | Price per m² is total value ÷ total area | REGA leaves its own average blank for 5 or fewer contracts; its average also appears trimmed |
| 4 | REGA 2025 rows for the same district and type are added together | Up to 3 rows each; they look like separate months (inference, not documented) |
| 5 | Proposed: exclude REGA 2025 Q3 from growth | It looks like about one month of data, not a quarter |
| 6 | Proposed: main comparison is H1 2024 vs H1 2025, apartments | Same season, complete periods, same definition |
| 7 | Proposed: if houses are analyzed, combine villa + duplex + floor | 2024 "villa" appears to include all three; comparing villa to villa would be wrong |
| 8 | MOJ property type is not used, except the "apartment" label in 2023 as a cross-check | Villas are almost absent from MOJ, so the "plot" label likely includes built houses |
| 9 | "Other" (أخرى) is not counted as a district | It is not a place |
