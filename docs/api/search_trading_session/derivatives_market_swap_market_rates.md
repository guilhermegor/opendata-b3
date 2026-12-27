---
nav: "Derivativos — Taxas de swap"
nav_order: 24
readme_order: 24
readme: |
  [`DerivativesMarketSwapMarketRatesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_swap_market_rates/) — taxas teóricas dos vértices das curvas de swap (`TS{aammdd}.ex_`, largura fixa).
---

# **Derivativos — taxas de mercado para swaps**

Leitura do arquivo `TS{aammdd}.ex_` da Pesquisa por Pregão: as taxas teóricas dos vértices das
curvas de swap, uma linha por vértice.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`DerivativesMarketSwapMarketRatesReader` baixa o arquivo do pregão de `date_ref` e devolve um
`DataFrame` tipado e com proveniência. O layout vem do documento da B3 `TaxaSwap.xls` ("Layout
Mercado de Derivativos - Taxas de Mercado para Swaps"); um arquivo real (`TS261204`, 30.589
registros) conferiu com o documento em largura, tipo e ordem de todos os campos.

O download é um ZIP com um `.ex_`, um executável autoextraível cujo final é outro ZIP com o texto
`TaxaSwap.txt`. O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**. Cada registro tem
72 caracteres, sem delimitador e sem cabeçalho, em Latin-1.

| Coluna | Tipo | Campo do documento |
|---|---|---|
| `IDENTIFICACAO_DA_TRANSACAO` | `string` | Identificação da transação (sequência, com zeros à esquerda) |
| `COMPLEMENTO_DA_TRANSACAO` | `string` | Complemento da transação (fixo `001`) |
| `TIPO_DE_REGISTRO` | `string` | Tipo de registro (fixo `01`) |
| `DATA_DE_GERACAO_DO_ARQUIVO` | `date` | Data de geração do arquivo |
| `CODIGO_DAS_CURVAS_A_TERMO` | `string` | Código das curvas a termo |
| `CODIGO_DA_TAXA` | `string` | Código da taxa |
| `DESCRICAO_DA_TAXA` | `string` | Descrição da taxa |
| `NUMERO_DE_DIAS_CORRIDOS_DA_TAXA_DE_JURO` | `Int64` | Número de dias corridos da taxa de juro |
| `NUMERO_DE_SAQUES_DA_TAXA_DE_JURO` | `Int64` | Número de saques da taxa de juro |
| `TAXA_TEORICA` | `Decimal` | Taxa teórica, já com o sinal |
| `CARACTERISTICA_DO_VERTICE` | `string` | Característica do vértice (`F` fixo, `M` móvel) |
| `CODIGO_DO_VERTICE` | `string` | Código do vértice (zeros à esquerda preservados) |

A taxa teórica vem em dois campos: o sinal (`+`/`-`) e 14 dígitos com **7 casas decimais
implícitas**. O _reader_ junta os dois em um `Decimal` exato (`-00001771580000` vira
`-177.1580000`), e a coluna do sinal não é emitida. Nenhuma coluna chega toda nula.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import DerivativesMarketSwapMarketRatesReader

df = DerivativesMarketSwapMarketRatesReader(date_ref=date(2026, 12, 4)).read()
print(df[["DESCRICAO_DA_TAXA", "NUMERO_DE_DIAS_CORRIDOS_DA_TAXA_DE_JURO", "TAXA_TEORICA"]].head())
```
