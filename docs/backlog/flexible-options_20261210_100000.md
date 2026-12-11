# #199 — leitor da tabela FlexibleOptions do BDI

Branch: `feat/199-flexible-options`.

## Checklist

- [x] Confirmar que não existe leitor: `git grep -n -i "FlexibleOptions" origin/main -- src` sem resultado
- [x] Contrato `BDI_FLEXIBLE_OPTIONS` de coluna completa (8 colunas, na ordem da fonte)
- [x] `BdiFlexibleOptionsReader`: paginado até a página vazia, `?sort=` nos oito campos
- [x] Tipos explícitos: `Int64` (contagem), `date` (vencimento) e `Decimal` (volume e preços)
- [x] Testes unitários com linhas copiadas da resposta real, sem rede
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md`, `bin/bdi_catalog.py` e `test_api_boundary.py` registrados
- [x] Reconciliação ao vivo (19/11 a 09/12, feriado 20/11, sábado 05/12)

## Documento do layout

**Não há documento de colunas da B3.** A API aponta, em `texts[].textPt`, para o
`Glossario do BDI_v3.pdf` (_Glossário Derivativos de balcão_, Dados Públicos, 05/10/2023); ele só
define o cálculo do volume (opção: quantidade remanescente vezes preço de exercício) e não lista
colunas. O layout foi **inferido da resposta real** (cabeçalho e rótulos que a própria API
declara). A issue pede confirmar o documento com o dono antes de escrever; sem documento a
confirmar, fica para a revisão: aceitar o layout inferido ou apontar outro.

## Medido ao vivo (10/12/2026)

- 13 pregões com dados de 19/11 a 09/12: 12 324 linhas, de 806 a 1 172 por pregão; 30/11 (1 172) e
  24 a 27/11 passam de mil e ocupam duas páginas; a página seguinte vem sempre vazia. `limitDate`
  `D-21`.
- 20/11 (feriado), 05/12 (sábado) e demais fins de semana vazios. 23/11 (segunda) também veio
  vazia, sem ser feriado: é o que a fonte serve.
- Cabeçalho de 8 colunas, linhas de 9 posições; a nona é sempre `null` (o base a descarta).
- Nenhuma coluna inteiramente nula (0 nulos nas 8 colunas nomeadas, 12 324 linhas).
- Chave (`TckrSymb`, `OptionType`, `OptionNeg`, `DueDate`) única em 27/11, 30/11 e 09/12; nenhuma
  linha duplicada por inteiro.
- `?sort=` nos oito campos: duas leituras de 30/11 iguais e na mesma ordem; mesmo conjunto de
  linhas que a leitura sem ordenação, mas em outra ordem.
- Leitura pelo próprio _reader_ contra o serviço: 30/11 = 1 172, 09/12 = 806, 20/11 = 0, 05/12 = 0.

## Decisões

- Colunas seguem os identificadores da API; nenhuma renomeada, nenhuma `INFERIDO_` (a fonte nomeia
  todas as que serve).
- `Decimal` na escala da fonte (preços com até sete casas), sem escolher precisão.
- `bin/bdi_catalog.py` ligava `FlexibleOptions` só a esta issue (#199); não há issue de migração
  antiga associada, então o PR fecha apenas a #199.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
