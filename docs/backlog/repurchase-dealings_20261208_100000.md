# #211 — leitor de negociações compromissadas (`RepurchaseDealings`)

Branch: `feat/211-repurchase-dealings`.

## Checklist

- [x] `BdiRepurchaseDealingsReader` em `daily_bulletin/repurchase_dealings.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_REPURCHASE_DEALINGS` de coluna completa (6 colunas, em ordem da fonte)
- [x] Documento de layout: glossário _Negociações compromissadas (Balcão)_, 15/12/2025
- [x] Conferido contra a resposta real: 228 datas (12/12/2025 a 11/11/2026), 1 701 linhas, 6 colunas
- [x] Paginação lida da fonte: página 2 vazia em 11/11/2026; tamanho de página 5 divide a data em duas
- [x] Valores financeiros em `Decimal`; prazo e número de negociações em `Int64`
- [x] Nenhuma coluna nula em nenhuma linha
- [x] Testes com trechos reais, irregularidades mantidas
- [x] Página de documentação e estado da tabela em `bin/bdi_catalog.py`

## Decisões

- Uma data tem no máximo uma linha por tipo de instrumento (10 no máximo), então uma página basta
  e não há `str_sort`. A chave (data, instrumento) é única nas 1 701 linhas.
- `TckrSymb` guarda o código do tipo de instrumento, não um ticker. O nome da fonte é mantido.
- O glossário chama os quatro campos numéricos de "campo alfanumérico"; a API os envia como
  números. Nomes, ordem e quantidade de colunas coincidem.
- O glossário diz D-1, mas na consulta de 08/12/2026 a última data servida era 11/11/2026.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
