---
nav: "Derivativos — Prêmio de referência de opções"
nav_order: 22
readme_order: 26
readme: |
  [`DerivativesMarketOptionReferencePremiumReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_option_reference_premium/) — prêmio de referência das opções de derivativos (`RE{aammdd}.ex_`, largura fixa).
---

# **Derivativos — prêmio de referência de opções**

Leitura do arquivo `RE{aammdd}.ex_` da Pesquisa por Pregão: o prêmio de referência de cada opção
do mercado de derivativos, uma linha por opção. O arquivo equivalente das ações (`PE{aammdd}.ex_`)
tem [outro _reader_](equities_option_reference_premiums.md).

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`DerivativesMarketOptionReferencePremiumReader` baixa o arquivo do pregão de `date_ref` e devolve
um `DataFrame` tipado e com proveniência. O arquivo é de largura fixa (68 caracteres por registro),
sem delimitador nem cabeçalho, no layout `Premio.xls` da B3 (`PS/PR/D105/0199`, "Prêmio de
Referência das Opções"). Os nomes das colunas são os rótulos do documento, em português, sem
acentos e em maiúsculas.

O download é um ZIP com um `.ex_`, um executável autoextraível cujo final é outro ZIP com o texto
(`Premio.txt`). O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**.

| Coluna | Posições | Tipo | Campo do documento |
|---|---|---|---|
| `IDENTIFICACAO_DA_TRANSACAO` | 1–6 | `string` | Identificação da Transação |
| `COMPLEMENTO_DA_TRANSACAO` | 7–9 | `string` | Complemento da Transação (fixo `001`) |
| `TIPO_DE_REGISTRO` | 10–11 | `string` | Tipo de Registro (fixo `01`) |
| `DATA_DE_REFERENCIA` | 12–19 | `date` | Data de Referência |
| `CODIGO_DA_MERCADORIA` | 20–22 | `string` | Código da Mercadoria |
| `TIPO_DE_MERCADO` | 23 | `string` | Tipo de Mercado (`3` disponível, `4` futuro) |
| `SERIE_OPCOES` | 24–27 | `string` | Série (Opções) |
| `INDICADOR_DE_TIPO_DE_OPCAO` | 28 | `string` | Indicador de Tipo de Opção (`C` compra, `V` venda) |
| `TIPO_DE_OPCAO` | 29 | `string` | Tipo de Opção (`A` americana, `E` europeia) |
| `DATA_DE_VENCIMENTO_DO_CONTRATO` | 30–37 | `date` | Data de Vencimento do Contrato |
| `PRECO_DE_EXERCICIO_OPCOES` | 38–52 | `Decimal` | Preço de Exercício (Opções) |
| `PRECO_DE_REFERENCIA_DA_OPCAO` | 53–67 | `Decimal` | Preço de Referência da Opção |
| `NUMERO_DE_CASAS_DECIMAIS` | 68 | `Int64` | Número de Casas Decimais |

Os dois preços trazem a vírgula implícita: o número de casas decimais é o do próprio registro
(`NUMERO_DE_CASAS_DECIMAIS`), e o valor chega como `Decimal` exato.

## Conferência com o arquivo real

`RE261204` (7.918 registros, 04/12/2026) segue o documento: todos os registros têm 68 caracteres,
complemento `001`, tipo de registro `01` e a data do pregão; tipo de mercado `3` ou `4`; indicador
`C`/`V`; tipo de opção `A`/`E`; e 2 ou 3 casas decimais (5.574 e 2.344 registros). Nenhuma coluna
vem inteiramente nula. Nenhuma divergência encontrada.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import DerivativesMarketOptionReferencePremiumReader

df = DerivativesMarketOptionReferencePremiumReader(date_ref=date(2026, 12, 4)).read()
print(df[["CODIGO_DA_MERCADORIA", "SERIE_OPCOES", "PRECO_DE_REFERENCIA_DA_OPCAO"]].head())
```
