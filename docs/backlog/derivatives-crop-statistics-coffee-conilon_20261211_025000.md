# #11 — leitor das estatísticas de safra, café Conilon aprovado (`CNLHarvestCoffeApprov`)

Branch: `feat/11-derivatives-crop-statistics-coffee-conilon`.

## Checklist

- [x] `BdiDerivativesCropStatisticsCoffeeConilonReader` em `daily_bulletin/derivatives_crop_statistics_coffee_conilon.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON` de coluna completa (8 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido contra a resposta real de 09/12/2026: 1 linha, 1 safra única, sem coluna nula
- [x] Paginação lida da fonte: a página 2 vem vazia; `int_max_pages = 1` declarado na classe
- [x] Contagens em `Int64`; participação em `Decimal` a partir do texto da fonte
- [x] Testes com trecho real e um caso sintético com zero à direita (`33.30`)
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- Colunas seguem os nomes de campo da API; os rótulos do _payload_ estão deslocados (`Agio` rotulado "Ágio++", `Base` "Agio+", `DesAgio` "Base") e não renomeiam colunas.
- `TCKR_SYMB` guarda a safra (`2026/2027`), não um código de negociação; o nome é o da B3.
- Cada linha traz um nono valor sem coluna, sempre nulo; a base o descarta.
- Layout inferido sem glossário da B3: depende da decisão do dono de 2026-12-10.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
