---
nav: "Cenários de margem (ativos líquidos)"
nav_order: 25
readme_order: 28
readme: |
  [`DerivativesMarketMarginScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_margin_scenarios/) — cenários de margem para ativos líquidos (`CN{aammdd}.zip`).
---

# **Cenários de margem para ativos líquidos**

Leitura do arquivo diário de **cenários de margem para ativos líquidos** da Pesquisa por Pregão
(`CN{aammdd}.zip`), publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`DerivativesMarketMarginScenariosReader` baixa o `CN{aammdd}.zip`, que contém outro ZIP com o
`CENLIQWEB.txt`: um arquivo separado por `;`, **sem linha de cabeçalho de colunas**. A primeira
linha é o registro de cabeçalho de três campos (`01;aaaammdd;CENLIQWEB.TXT`) e as demais são
registros `02`.

O layout vem de `CenariosdeMargemparaAtivosLiquidos-Atualizado.xlsx` (aba
`CENÁRIOS MARGEM ATIVOS LIQUIDOS`; glossário v1.1, 05/10/2023), conferido contra o arquivo real de
`07/12/2026` (136.458 registros).

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DATA` | Data do registro de cabeçalho, repetida em toda linha | `datetime.date` |
| `TIPO_DE_REGISTRO` | Tipo do registro (fixo `02`) | texto |
| `NOME_DO_FPR` | Nome do FPR (15 posições; os espaços à direita são removidos) | texto |
| `VERTICE_CODIGO_DA_DISTRIBUICAO` | Código do vértice | `Int64` |
| `ID_DO_CENARIO` | ID do cenário (9998 neutro, 9999 alta, 10000 baixa) | `Int64` |
| `VALOR` | Valor do FPR (17.4: inteiro com sinal, quatro casas decimais) | `Decimal` |
| `FATOR_CENARIO_OPCAO_COM_AJUSTE` | Fator (fixo zero no layout) | `Decimal` |
| `CHOQUE_CENARIO_MAIS_OPCAO_COM_AJUSTE` | Choque (+) (fixo zero no layout) | `Decimal` |
| `CHOQUE_CENARIO_MENOS_OPCAO_COM_AJUSTE` | Choque (-) (fixo zero no layout) | `Decimal` |
| `TIPO_DE_CHOQUE` | Tipo de choque (`A` aditivo, `M` multiplicativo) | texto |

Os valores são reescalados como texto (inteiro dividido por 10^4), sem passar por `float`. A escala
de quatro casas foi confirmada contra a tabela `MarginScenarios` do BDI, igual linha a linha ao
arquivo em `07/12/2026`; o arquivo baixa 788 KB em uma requisição, contra 137 do BDI.

### Diferenças entre o documento e o arquivo real

- Nenhuma divergência de campos. `FATOR_CENARIO_OPCAO_COM_AJUSTE`, `CHOQUE_CENARIO_MAIS_OPCAO_COM_AJUSTE` e `CHOQUE_CENARIO_MENOS_OPCAO_COM_AJUSTE` são zero em
  100% dos registros, como o layout declara; seguem no contrato para que uma mudança futura apareça.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import DerivativesMarketMarginScenariosReader

df = DerivativesMarketMarginScenariosReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
