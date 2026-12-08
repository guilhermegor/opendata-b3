# #193 — leitor da negociação consolidada (`ConsolidatedRecords`)

Branch: `feat/193-consolidated-records`.

## Checklist

- [x] `BdiConsolidatedRecordsReader` em `daily_bulletin/consolidated_records.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_CONSOLIDATED_RECORDS` de coluna completa (17 colunas, em ordem da fonte)
- [x] Documento de layout: glossário _Negociação consolidada (Balcão)_, 15/12/2025
- [x] Conferido contra a resposta real de 04/12/2026: 229 810 linhas em 230 páginas, 17 colunas
- [x] Paginação lida da fonte (`int_max_pages = None`) e ordem única `?sort=` verificada
- [x] Preços, quantidade e volume em `Decimal`; número de negócios em `Int64`
- [x] Testes com trechos reais, irregularidades mantidas
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- Sem `sort`, a leitura devolveu 229 810 linhas com só 207 531 distintas. Com
  `TckrSymb,SettlementDt,BusinessClass`, as 229 810 são distintas.
- `NUMBER_OF_TRADES` é nulo em todas as linhas; `OSC` e `ISIN` são `-` em todas. Ficam no contrato
  porque a fonte as envia.
- `MAXIMUM` vem cerca de 10⁸ vezes o `CLOSING`, contra o glossário. Mantido como enviado; a decisão
  de corrigir ou não é do dono.
- O `INSTRUMENT_CODE` `CCCB` não consta do glossário.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
