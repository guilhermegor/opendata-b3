# #17 — leitor do resumo das operações de derivativos (`DerivativesOperation2`)

Branch: `feat/17-derivatives-summary-trades`.

## Checklist

- [x] `BdiDerivativesSummaryTradesReader` em `daily_bulletin/derivatives_summary_trades.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_SUMMARY_TRADES` de coluna completa (10 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido contra a resposta real de 10/12/2026: 116 linhas, `ORDER_COL` único, nenhuma coluna nula
- [x] Paginação lida da fonte: as páginas 2 e 3 são idênticas à 1, então `int_max_pages = 1`
- [x] Volumes em `Decimal` a partir do texto da fonte
- [x] Testes com trechos reais
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- `TCKR_SYMB` não é chave: 100 valores distintos em 116 linhas (linhas de subtotal têm ticker vazio). A chave é `ORDER_COL`.
- `DERIVATIVES` tem rótulo "Commodity" na fonte; o nome do campo é mantido.
- Cada linha traz um 11º valor sem coluna, sempre nulo; a base o descarta.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
