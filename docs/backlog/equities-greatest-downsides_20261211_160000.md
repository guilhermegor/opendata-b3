# #20 — leitor das maiores baixas do mercado à vista (`InCashMarketBiggestLow`)

Branch: `feat/20-equities-greatest-downsides`.

## Checklist

- [x] `BdiEquitiesGreatestDownsidesReader` em `daily_bulletin/equities_greatest_downsides.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_EQUITIES_GREATEST_DOWNSIDES` de coluna completa (4 colunas, em ordem da fonte)
- [x] Layout inferido do payload ao vivo (a B3 não publica glossário para a tabela)
- [x] Conferido ao vivo em 7 pregões (01–04, 08–10/12/2026): 10 linhas por pregão no payload e no _reader_, `TCKR_SYMB` único, nenhuma coluna nula; 05/12 (sábado) vem vazio
- [x] Paginação lida da fonte: `pageCount` 1 e a página 2 é idêntica à 1, então `int_max_pages = 1`
- [x] Preço e oscilação em `Decimal` a partir do texto da fonte
- [x] Testes com trechos reais
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- `OscillationDesc` é mantido como a fonte envia (`OSCILLATION_DESC`); a tabela irmã #21 (`InCashMarketBiggestHighs`) chama o mesmo campo de `Oscillation`.
- Cada linha traz um 5º valor sem coluna, sempre nulo; a base o descarta.
- O issue previa navegador _headless_; não é preciso: o endpoint JSON do BDI serve a tabela.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
