# Ledger — options_settlement_calendar (#81)

- [x] Contract `market_files/options_settlement_calendar.py` (`MES`, `DIA`, `DETALHE`), validated on the live page of 2026-12-08 (two year tables, 2026 and 2027).
- [x] Reader `OptionsSettlementCalendarReader` (stdlib HTML table parser, header pinned, `DIA` as `date`).
- [x] Tests, docs page, API boundary snapshot, mkdocs nav.
- [x] Divergência do stpstone: a página agora traz a data completa e três linhas por mês par; o stpstone reconstruía ano e dia por posição e preenchia `DETALHE` por heurística.
- [ ] Open: the layout decision lists the dataset under `platforms`; the section follows the issue surface (`market_files`).

Completed — kept as a record once the PR merges.
