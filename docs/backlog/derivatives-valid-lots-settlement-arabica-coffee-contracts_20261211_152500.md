# #19 — leitor da tabela ValidLotsSettle do BDI (café Arábica)

Branch: `feat/19-derivatives-valid-lots-settlement-arabica-coffee`.

## Checklist

- [x] Confirmar que não existe leitor: `git grep -n -i "ValidLotsSettle\|valid_lots" origin/main -- src tests docs` sem resultado
- [x] Confirmar que não duplica a #190 (`CNLValidLotsSettle`, Conilon): outro endpoint, 8 colunas contra 9
- [x] Contrato de coluna completa (9 colunas, na ordem da fonte)
- [x] `BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader`: paginado até a página vazia, sem `?sort=`
- [x] Tipos explícitos: `Int64` (contagens de lotes) e `Decimal` (percentuais)
- [x] Testes unitários com linhas copiadas da resposta real de 10/12/2026, sem rede
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md`, `bin/bdi_catalog.py` e `test_api_boundary.py` registrados
- [x] Reconciliação ao vivo (12/11 a 11/12/2026)

## Documento do layout

**Não há documento da B3.** O layout foi inferido do payload ao vivo (cabeçalho, rótulos e dicas
que a própria API declara). Decisão do dono: sem documento, o layout inferido é aceito.

## Medido ao vivo (11/12/2026)

- 19 pregões de 13/11 a 10/12/2026: 135 linhas no payload, 135 no _reader_; de 6 a 8 linhas por
  pregão, todas `Z26`. Página 2 vazia (não repete a 1). 11/12 e anteriores a 13/11: vazio.
- `TCKR_SYMB` único em todo pregão; `TOTAL = AGIO + BASE + DES_AGIO + NON_STANDARD` em toda linha.
- Nenhuma coluna inteiramente nula. `AGIO` e `NON_STANDARD` valem 0 em todos os pregões.
- Cabeçalho de 9 colunas, linhas de 10 posições; a décima é sempre `null` (o base a descarta).
- `?sort=TckrSymb` devolve os mesmos bytes que a requisição sem ordenação.

## Decisões

- Colunas seguem os identificadores da API; nenhuma renomeada, nenhuma `INFERIDO_`.
- `int_max_pages = None` porque a página 2 vem vazia; sem `?sort=`, porque a tabela nunca chega
  perto do limite de página.
- A tabela não traz data; nenhuma coluna de data foi inventada.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
