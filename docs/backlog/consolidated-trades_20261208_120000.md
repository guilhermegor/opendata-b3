# #43 — leitor de negócios consolidados do pregão

Branch: `feat/43-consolidated-trades`.

## Checklist

- [x] Base privada da família de downloads de `arquivos.b3.com.br` (fluxo do _token_, linha de status, vírgula decimal)
- [x] `ConsolidatedTradesReader` sobre a base, contrato de coluna completa (Glossário v3, 15/05/2023)
- [x] Testes unitários sem rede (fluxo do _token_, tipagem, linha de status)
- [x] Páginas em `docs/api/market_files/`, `mkdocs.yml`, README e visão geral da API
- [ ] #44 (`TradeInformationConsolidatedAfterHoursFile`) sobre a mesma base, em outro PR
- [ ] `/release-py` depois do merge

## Decisões

- O contrato é de coluna completa: os arquivos reais de 2025-09-01, 2026-12-04 e 2026-12-07 trazem
  exatamente as 15 colunas do glossário.
- O glossário diz `DD/MM/AAAA` para `RptDt`, mas o arquivo traz data ISO.
- O glossário e as amostras reais foram conferidos; o PDF do glossário do arquivo regular não foi
  relido nesta branch, as descrições das colunas vêm do glossário do _after-market_ (mesmos termos).
