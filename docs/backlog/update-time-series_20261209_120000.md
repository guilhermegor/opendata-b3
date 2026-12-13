# #104 — série de atualização da Pesquisa por pregão

Branch: `feat/104-update-time-series`.

## Checklist

- [x] Contrato `UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES` (cobertura total)
- [x] `UpdatesSearchByTradingSessionUpdateTimeSeriesReader` em `market_files`
- [x] Testes unitários sem rede, página `docs/api/market_files/...` e `mkdocs.yml`

## Decisões

- A página é HTML estático (confirmado em 2026-12-09): `requests` basta, sem navegador headless e
  sem o extra `scraping`.
- Colunas da fonte antiga mantidas (`ARQUIVOS_CLEARING_B3`, `DATA_ATUALIZACAO`); `INFERIDO_GRUPO`
  acrescentada a partir do cabeçalho da tabela. Os XPaths fixos de até 99 linhas viraram
  `parse_html_tables`.
- Sem mudança no `README.md`: ele não lista os leitores de `market_files`.
