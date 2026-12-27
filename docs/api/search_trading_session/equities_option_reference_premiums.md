---
nav: "Ações — Prêmio de referência de opções"
nav_order: 22
readme_order: 26
readme: |
  [`EquitiesOptionReferencePremiumsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/equities_option_reference_premiums/) — prêmio de referência das opções de ações e BDRs (`PE{aammdd}.ex_`).
---

# **Ações — prêmio de referência de opções**

Leitura do arquivo `PE{aammdd}.ex_` da Pesquisa por Pregão: o prêmio teórico de cada opção de ação
ou BDR autorizada à negociação, uma linha por opção. O arquivo equivalente dos derivativos
(`RE{aammdd}.ex_`) tem [outro _reader_](derivatives_market_option_reference_premium.md).

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`EquitiesOptionReferencePremiumsReader` baixa o arquivo do pregão de `date_ref` e devolve
um `DataFrame` tipado e com proveniência. Os nomes das colunas seguem os rótulos do documento da B3
`Premio-de-Acoes.xlsx` ("Layout Mercado de Ações - Prêmio de Referência para Opções de Ações"), em
português.

O download é um ZIP com um `.ex_`, um executável autoextraível cujo final é outro ZIP com o texto.
O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**.

| Coluna | Tipo | Campo do documento |
|---|---|---|
| `DATA_DE_GERACAO_DO_ARQUIVO` | `date` | Data de geração do arquivo (primeira linha, repetida em cada linha) |
| `CODIGO_DA_OPCAO` | `string` | Código da opção |
| `TIPO_DE_OPCAO` | `string` | Tipo de opção (`C` compra, `V` venda) |
| `MODELO_DE_OPCAO` | `string` | Modelo de opção (`A` americana, `E` europeia) |
| `DATA_DE_VENCIMENTO` | `date` | Data de vencimento |
| `PRECO_DE_EXERCICIO` | `Decimal` | Preço de exercício |
| `PREMIO_DE_REFERENCIA` | `Decimal` | Prêmio de referência |
| `VOLATILIDADE_POR_PRECO_DE_EXERCICIO` | `Decimal` | Volatilidade por preço de exercício |

## Conferência com o arquivo real

`PE261204` (63.678 opções, 04/12/2026) segue o documento: primeira linha com a data (`AAAAMMDD`),
depois sete campos separados por `;`, com ponto como separador decimal. A volatilidade vai de 0,0 a
182,4, com 11 casas decimais. O _stpstone_ a lê como volatilidade implícita; a B3 só a rotula como
acima.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import EquitiesOptionReferencePremiumsReader

df = EquitiesOptionReferencePremiumsReader(date_ref=date(2026, 12, 4)).read()
print(df[["CODIGO_DA_OPCAO", "PRECO_DE_EXERCICIO", "PREMIO_DE_REFERENCIA"]].head())
```
