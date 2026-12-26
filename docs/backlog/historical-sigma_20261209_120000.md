# Ledger — historical_sigma (#65)

- [x] Contract `market_files/historical_sigma.py` (11 JSON keys, upper-snake), validated on the live payload of 2026-12-08 (447 rows, 4 pages).
- [x] Reader `HistoricalSigmaReader` (pagination by `totalRecords`, Decimal for pt-BR numbers).
- [x] Tests, docs page, API boundary snapshot, mkdocs nav.
- [ ] Open: B3 states neither the annualisation convention nor a layout document; the section (`market_files`) follows the issue surface, while the layout decision lists the dataset under `indexes`.

Completed — kept as a record once the PR merges.
