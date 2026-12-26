---
nav: "Derivativos — Indicadores econômicos e agropecuários"
nav_order: 23
readme_order: 23
readme: |
  [`DerivativesMarketEconomicAgriculturalIndicatorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_economic_agricultural_indicators/) — indicadores econômicos e agropecuários do pregão, com a escala decimal de cada registro (`ID{aammdd}.ex_`, largura fixa).
---

# **Derivativos — indicadores econômicos e agropecuários**

Leitura do arquivo `ID{aammdd}.ex_` da Pesquisa por Pregão: os indicadores econômicos e
agropecuários do pregão (Ibovespa, câmbio, juros, títulos da dívida externa, etc.), uma linha por
indicador e data.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`DerivativesMarketEconomicAgriculturalIndicatorsReader` baixa o arquivo do pregão de `date_ref` e
devolve um `DataFrame` tipado e com proveniência. O layout vem do documento da B3 `Indica.xls`
("Layout Mercado de Derivativos - Indicadores Econômicos e Agropecuários", versões Parcial e Final
com planilhas idênticas). Um arquivo real (`ID261207`, 5.133 registros, duas datas de geração)
conferiu com o documento em largura e posição de todos os campos.

O download é um ZIP com um `.ex_`, executável autoextraível cujo final é outro ZIP com o texto
`Indic.txt`. O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**. Cada registro tem
109 caracteres, sem delimitador e sem cabeçalho, em Latin-1.

Os nomes das colunas são os rótulos do layout da B3, em português, sem acento.

| Coluna | Tipo | Campo do documento |
|---|---|---|
| `IDENTIFICACAO_DA_TRANSACAO` | `string` | Identificação da transação (sequência) |
| `COMPLEMENTO_DA_TRANSACAO` | `string` | Complemento da transação (fixo `001`) |
| `TIPO_DE_REGISTRO` | `string` | Tipo de registro (fixo `01`) |
| `DATA_DE_GERACAO_DO_ARQUIVO` | `date` | Data de geração do arquivo |
| `GRUPO_DO_INDICADOR` | `string` | Grupo do indicador |
| `CODIGO_DO_INDICADOR` | `string` | Código do indicador |
| `VALOR_DO_INDICADOR_NA_DATA` | `Decimal` | Valor do indicador na data, com sinal e escala aplicados |
| `NUMERO_DE_DECIMAIS_DO_VALOR` | `Int64` | Número de decimais do valor |

O campo de valor (25 posições) traz o sinal (`+`/`-`) na primeira posição e 24 dígitos. O _reader_
divide os dígitos por `10 ** NUMERO_DE_DECIMAIS_DO_VALOR` do próprio registro (de `00` a `11`) e devolve
um `Decimal` exato. O `Filler` (posições 74-109) não é emitido.

## Divergências

- A "Tabela 1" do documento lista 6 grupos (`IA DE RT BV ME ID`), mas o arquivo real traz 29
  (`RT` tem 4.986 dos registros). `GRUPO_DO_INDICADOR` é, por isso, texto livre.
- O documento não menciona o sinal; ele aparece no primeiro caractere do campo de valor.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import DerivativesMarketEconomicAgriculturalIndicatorsReader

df = DerivativesMarketEconomicAgriculturalIndicatorsReader(date_ref=date(2026, 12, 7)).read()
print(df[["GRUPO_DO_INDICADOR", "CODIGO_DO_INDICADOR", "VALOR_DO_INDICADOR_NA_DATA"]].head())
```
