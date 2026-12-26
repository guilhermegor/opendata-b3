# #9 — leitor das opções de compra mais negociadas (`OptionsPurshase`)

Branch: `feat/9-derivatives-calls-most-traded`.

## Checklist

- [x] `BdiDerivativesCallsMostTradedReader` em `daily_bulletin/derivatives_calls_most_traded.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_CALLS_MOST_TRADED` de coluna completa (5 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido contra a resposta real de 09/12/2026: 5 linhas, 5 tickers únicos, sem coluna nula
- [x] Paginação lida da fonte: a página 2 repete a página 1, então `int_max_pages = 1`
- [x] Preço de exercício, volume e participação em `Decimal` a partir do texto da fonte
- [x] Testes com trechos reais
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- O nome do _endpoint_ é a grafia da B3, `OptionsPurshase`; é mantido.
- Cada linha traz um sexto valor sem coluna, sempre nulo; a base o descarta.
- `VLM_TRADED_DAY` está em R$ mil, como rotula a fonte ("Volume (R$) mil").
- `DUE_DATE` chega como _timestamp_ (`T20:59:59`) e é tipado como data.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
