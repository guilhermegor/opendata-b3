# #44 — leitor dos negócios consolidados do after-market

Branch: `feat/44-consolidated-trades-after-mkt`. Closes #44.

## Checklist

- [x] Contrato `consolidated_trades_after_mkt` (15 colunas, coluna completa)
- [x] `BdiConsolidatedTradesAfterMktReader` sobre a base privada de negócios consolidados
- [x] Testes unitários offline (fluxo de _token_, tipagem, `Decimal` exato)
- [x] Página `docs/api/daily_bulletin/consolidated_trades_after_mkt.md` e índice da seção
- [x] Tabelas do README e do `mkdocs.yml` regeneradas (`--check` verde)
- [x] Leitura real de 11/12/2026: 54 instrumentos, 15 colunas, nenhuma não documentada
- [ ] `/release-py` ao mergear

## Notas

- O arquivo é idêntico em layout ao do pregão regular; só muda o `fileName`.
- O `stpstone` preenchia nulos com `-1` e fazia `bfill` em `TRAD_QTY`; aqui os vazios ficam nulos,
  porque `-1` e valor propagado seriam dados inventados.
