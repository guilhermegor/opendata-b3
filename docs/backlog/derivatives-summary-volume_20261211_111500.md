# #18 — leitor do resumo de derivativos (`DailyAverageDerivatives2`)

Branch: `feat/18-derivatives-summary-volume`.

## Checklist

- [x] `BdiDerivativesSummaryVolumeReader` em `daily_bulletin/derivatives_summary_volume.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_SUMMARY_VOLUME` de coluna completa (4 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela; o glossário só tem `DerivativesOpenPositionFile`)
- [x] Conferido contra a resposta real de 10/12/2026: 9 linhas, `COL_ORDER` único, nenhuma coluna nula
- [x] Paginação lida da fonte: as páginas 2 e 3 são idênticas à 1 (mesmo SHA-256), então `int_max_pages = 1`
- [x] Totais em `Decimal` a partir do texto da fonte (as médias têm parte fracionária)
- [x] Testes com trechos reais
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- `TCKR_SYMB` carrega o período (rótulo "Período" na fonte), não um ticker; o nome do campo é mantido.
- Os totais são contagens de contratos, não R$: a linha `Dia` sem minis coincide com `TOTAL GERAL SEM MÍNIS` de `DerivativesOperation2`.
- Cada linha traz um 5º valor sem coluna, sempre nulo; a base o descarta.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
