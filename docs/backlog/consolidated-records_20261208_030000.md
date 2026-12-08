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
- A B3 mistura, na mesma sessão, linhas com o preço máximo multiplicado por 10⁸ (vírgula perdida) e
  linhas certas (03/12/2026, 16/11/2026, 15/09/2026, 10/03/2026, 16/12/2025; 04/12/2026 só
  erradas; 10/09/2025 só certas). Decisão do dono (08/12/2026): `MAXIMUM` corrigido, `MAXIMUM_RAW`
  como enviado, ambos `Decimal`.
- Regra por linha: se `MAXIMUM_RAW / 10⁸ >= MINIMUM`, divide por 10⁸ (exato); depois exige
  `MINIMUM <= AVERAGE <= MAXIMUM` (tolerância 0,000001). Não fecha, ou entrada ausente, zero ou
  negativa: `MAXIMUM` nulo. `CLOSING` não entra na conferência.
- Conferência: 04/12/2026 completo e amostras de 6 outras sessões resultaram em 0 linhas nulas; nenhuma
  outra coluna de preço é escalada.
- `ISIN`, `NUMBER_OF_TRADES`, `OSC` e `QUANTITY` variam por linha; nenhuma está toda nula ou toda
  `-` como regra.
- `MAXIMUM_RAW` é acrescentado por `read()` sobre a base, que não foi alterada; contrato e
  proveniência ficam como estavam.
- O `INSTRUMENT_CODE` `CCCB` não consta do glossário.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
