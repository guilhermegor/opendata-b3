# #12 — leitor das ações mais negociadas a termo (`Forward`)

Branch: `feat/12-derivatives-forwards-most-traded`.

## Checklist

- [x] `BdiDerivativesForwardsMostTradedReader` em `daily_bulletin/derivatives_forwards_most_traded.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_FORWARDS_MOST_TRADED` de coluna completa (7 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido contra a resposta real de 09/12/2026: 5 linhas, 5 tickers únicos, sem coluna nula
- [x] Paginação lida da fonte: a página 2 repete a página 1, então `int_max_pages = 1`
- [x] Fechamento, volume e participação em `Decimal` a partir do texto da fonte
- [x] Testes com trechos reais
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- O nome do _endpoint_ é `Forward`.
- Cada linha traz um oitavo valor sem coluna, sempre nulo; a base o descarta.
- `COD`, `CLOSING` e `TRAD_QTY` chegam sem rótulo e ocultos (`hideColumn`), mas com dado em todas
  as linhas: mantidos, sem prefixo `INFERIDO_` porque a fonte os nomeia.
- `TCKR_SYMB` e `COD` mantêm o preenchimento de espaços da B3; nenhum dado é reescrito.
- `VLM_TRADED_DAY` está em R$ mil, como rotula a fonte ("Volume (R$) mil").

## Concluído — mantido como registro

A lista de verificação está toda marcada.
