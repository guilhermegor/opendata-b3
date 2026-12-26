# #14 — leitor dos locais de formação de lotes, café tipo 4/5 (`DistrionCoffeLocation`)

Branch: `feat/14-production-batch-formation-45-coffee`.

## Checklist

- [x] `BdiDerivativesProductionBatchFormation45CoffeeReader` em `daily_bulletin/derivatives_production_batch_formation_45_coffee.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_45_COFFEE` de coluna completa (8 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido contra a resposta real de 09/12/2026: 17 linhas, 17 locais únicos, `BatchQuant` nulo em todas
- [x] Paginação lida da fonte: a página 2 repete a página 1, então `int_max_pages = 1` declarado
- [x] Contagens em `Int64`; participação em `Decimal` a partir do texto da fonte
- [x] Testes com trechos reais, incluindo zero à direita (`7.10`) que distingue texto de float
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- O nome do _endpoint_ é a grafia da B3, `DistrionCoffeLocation`; é mantido.
- `TCKR_SYMB` guarda o local (estado, cidade, armazém), não um código de negociação.
- Os rótulos da B3 coincidem com os nomes dos campos (diferente de `CNLHarvestCoffeApprov`).
- `BATCH_QUANT` é nulo em todas as linhas, mas é coluna da fonte: mantida, tipada `Int64`.
- Cada linha traz um nono valor sem coluna, sempre nulo; a base o descarta.
- Layout inferido do _payload_ ao vivo, conforme a decisão do dono de 2026-12-10.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
