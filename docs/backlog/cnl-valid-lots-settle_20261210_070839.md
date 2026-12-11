# #190 — leitor da tabela CNLValidLotsSettle do BDI

Branch: `feat/190-cnl-valid-lots-settle`.

## Checklist

- [x] Confirmar que não existe leitor: `git grep -n -i "CNLValidLots" origin/main -- src` sem resultado
- [x] Contrato `BDI_CNL_VALID_LOTS_SETTLE` de coluna completa (8 colunas, na ordem da fonte)
- [x] `BdiCnlValidLotsSettleReader`: paginado até a página vazia, sem `?sort=`
- [x] Tipos explícitos: `Int64` (contagens de lotes) e `Decimal` (percentuais)
- [x] Testes unitários com linhas copiadas da resposta real de 09/12/2026, sem rede
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md`, `bin/bdi_catalog.py` e `test_api_boundary.py` registrados
- [x] Reconciliação ao vivo (09/12, 18/11, feriado 20/11, sábado 05/12)

## Documento do layout

**Não há documento da B3.** O glossário de Dados Públicos não lista PDF para esta tabela nem para a
irmã Arábica (`ValidLotsSettle`, #19). O layout foi **inferido da resposta real** (cabeçalho,
rótulos e dicas que a própria API declara). A issue pede confirmar o documento com o dono antes de
escrever; sem documento a confirmar, fica para a revisão: aceitar o layout inferido ou apontar outro.

## Medido ao vivo (10/12/2026)

- 20 pregões de 11/11 a 09/12/2026: uma linha cada (`X26` até 19/11, `F27` desde 23/11). Página 2
  vazia. 10/10 a 10/11/2026 vazios. 20/11 (feriado) e 05/12 (sábado): vazio. `limitDate` `D-21`.
- Cabeçalho de 8 colunas, linhas de 9 posições; a nona é sempre `null` (o base a descarta).
- Nenhuma coluna inteiramente nula. `AGIO` e `BASE` valem 0 em todos os pregões (zero, não nulo).
- Os campos `Base`, `DesAgio` e `Perce` têm rótulos de outra coluna; mantidos como a fonte envia.
- `ValidLotsSettle` (Arábica) tem outro desenho (9 colunas, 6 linhas em 09/12): fica na #19.

## Decisões

- Colunas seguem os identificadores da API; nenhuma renomeada, nenhuma `INFERIDO_` (a fonte nomeia
  todas as que serve).
- Sem `?sort=`: uma linha por sessão; o `?sort=Tckr` devolve os mesmos bytes.
- A tabela não traz data; nenhuma coluna de data foi inventada.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
