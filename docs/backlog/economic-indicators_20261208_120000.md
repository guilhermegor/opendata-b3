# #197 — leitor da tabela EconomicIndicators do BDI

Branch: `feat/197-economic-indicators`.

## Checklist

- [x] Contrato `BDI_ECONOMIC_INDICATORS` de coluna completa (7 colunas, na ordem da fonte)
- [x] `BdiEconomicIndicatorsReader`: uma página, sem `?sort=`, `TckrSymb` renomeado para `ASST`
- [x] Tipos explícitos: data, texto para as cinco colunas descritivas, `Decimal` para o valor
- [x] Testes unitários com trechos de respostas reais (inteiros no lugar de decimais, descrição com
      espaço no fim, segmento escrito de duas formas, indicador repetido)
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md` e `bin/bdi_catalog.py` registrados

## Documento

Glossário "Indicadores Econômicos (BDI)", 30/11/2023 (`Glossario_Indicadores_economicos.pdf`),
confirmado pelo dono. Não é o PDF "EconomicIndicatorPriceFile".

## Medido ao vivo (08/12/2026)

- Seis pregões lidos dentro do `limitDate` (`D-21`): 17/11, 23/11, 27/11, 01/12, 04/12 e 07/12/2026.
  De 441 a 458 linhas, 2 666 no total; página 2 de 04/12 vazia; 20/11 (feriado) e 05/12 (sábado)
  sem linhas. Uma página basta.
- Nenhuma coluna toda nula, nenhuma coluna com nulo, `""` ou `"-"` em qualquer pregão.
- Linhas sempre com sete posições, igual ao cabeçalho.
- Tipos JSON: o valor vem ora inteiro, ora com até oito casas.

## Divergência com o glossário (para o dono)

- O glossário lista seis colunas (Ativo a Valor); a fonte envia as mesmas, na mesma ordem, e uma
  sétima antes delas, `RptDt` (Data). Mantida, pois identifica o pregão. A decisão de manter ou
  descartar a coluna é do dono.

## Decisões

- O campo da API `TckrSymb` traz o _Ativo_ (código da mercadoria, tooltip da B3: "Mercadoria
  associada ao contrato"); renomeado para `ASST` via `dict_field_renames`, como já faz
  `historical_exchange`.
- A fonte não é limpa: o par ativo + indicador repete três vezes (descrições diferentes, mesmo
  valor), `DI1` escreve o segmento de duas formas e uma descrição termina em espaço. Mantidos como
  a fonte envia e documentados.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
