# #10 — leitor das estatísticas de safra, café Arábica 4/5 aprovado (`HarvestCoffeApprov`)

Branch: `feat/10-derivatives-crop-statistics-coffee-45`.

## Checklist

- [x] `BdiDerivativesCropStatisticsCoffee45Reader` em `daily_bulletin/derivatives_crop_statistics_coffee_45.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45` de coluna completa (8 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido contra a resposta real de 09/12/2026: 2 linhas, 2 safras únicas, sem coluna nula
- [x] Paginação lida da fonte: a página 2 repete a página 1, então `int_max_pages = 1` (padrão da base)
- [x] Contagens em `Int64`; participação em `Decimal` a partir do texto da fonte
- [x] Testes com trechos reais
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- O nome do _endpoint_ é a grafia da B3, `HarvestCoffeApprov`; é mantido.
- `TCKR_SYMB` guarda a safra (`2025/2026`), não um código de negociação; o nome é o da B3.
- `TOTA` (total do lote) e `TOTAL` (ágio + base + deságio, medido em dois pregões; a dica da B3 omite a
  base) são colunas distintas da fonte.
- Cada linha traz um nono valor sem coluna, sempre nulo; a base o descarta.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
