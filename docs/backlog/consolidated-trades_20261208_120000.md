# #43 — leitor de negócios consolidados do pregão

Branch: `feat/43-consolidated-trades`.

## Checklist

- [x] Base privada da família de downloads de `arquivos.b3.com.br` (fluxo do _token_, linha de status, vírgula decimal)
- [x] `BdiConsolidatedTradesReader` sobre a base, contrato de coluna completa (Glossário v3, 15/05/2023)
- [x] Testes unitários sem rede (fluxo do _token_, tipagem, linha de status)
- [x] Páginas em `docs/api/daily_bulletin/`, `mkdocs.yml`, README e visão geral da API
- [ ] #44 (`TradeInformationConsolidatedAfterHoursFile`) sobre a mesma base, em outro PR
- [ ] `/release-py` depois do merge

## Decisões

- O contrato é de coluna completa: os arquivos reais de 2025-09-01, 2026-12-04 e 2026-12-07 trazem
  exatamente as 15 colunas do glossário.
- O glossário diz `DD/MM/AAAA` para `RptDt`, mas o arquivo traz data ISO.
- O glossário regular (`TradeInformationConsolidatedFileV3_PT.pdf`, 15/05/2023) tem as mesmas 15 colunas,
  confirmado pelo dono.
- Decisão do dono (2026-12-08): o _reader_ fica em `daily_bulletin`, não em `market_data`, porque a B3 o
  publica na página do Boletim Diário.
