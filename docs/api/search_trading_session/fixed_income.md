---
nav: "Renda fixa — Preços e taxas"
nav_order: 21
readme_order: 25
readme: |
  [`FixedIncomeReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/fixed_income/) — preço unitário e taxas dos ativos de renda fixa (`RF{aammdd}.ex_`; colunas inferidas).
---

# **Renda fixa — preços e taxas**

Leitura do arquivo `RF{aammdd}.ex_` da Pesquisa por Pregão: preço unitário e taxas por ativo de
renda fixa (hoje, os tickers dos ETFs de renda fixa), uma linha por ativo.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`FixedIncomeReader` baixa o arquivo do pregão de `date_ref` e devolve um `DataFrame` tipado e com
proveniência. O download é um ZIP com um `.ex_` (executável autoextraível com outro ZIP anexado),
aberto em memória e **nunca executado**; o texto interno é `;`-delimitado, em Latin-1.

!!! warning "Colunas inferidas"
    A B3 **não publica layout** para este arquivo. Todas as colunas são inferidas dos dados
    (`RF261204` e `RF261208`, 79 registros cada) e por isso levam o prefixo `INFERIDO_`; nenhuma
    consta de um documento da B3. Evidência: o vencimento `20500815` está exatamente 8655 dias
    corridos após 2026-12-04, o que fixa o sentido dos dois prazos; os códigos são tickers de ETF
    (`...ETF11`); as três taxas vieram constantes em `1.0` nas duas capturas.

A primeira linha do arquivo traz só a data do arquivo (`20261204`); o _reader_ a repete em cada
registro.

| Coluna | Tipo | Evidência |
|---|---|---|
| `INFERIDO_DATA_ARQUIVO` | `date` | primeira linha do arquivo |
| `INFERIDO_CODIGO_ATIVO` | `string` | ticker do ativo |
| `INFERIDO_DATA_VENCIMENTO` | `date` | `20500815` |
| `INFERIDO_PRAZO_DIAS_UTEIS` | `Int64` | dias úteis até o vencimento |
| `INFERIDO_PRAZO_DIAS_CORRIDOS` | `Int64` | dias corridos até o vencimento (8655) |
| `INFERIDO_PRECO_UNITARIO` | `Decimal` | preço por cota |
| `INFERIDO_TAXA_COMPRA` | `Decimal` | taxa de compra |
| `INFERIDO_TAXA_VENDA` | `Decimal` | taxa de venda |
| `INFERIDO_TAXA_INDICATIVA` | `Decimal` | taxa indicativa |

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import FixedIncomeReader

df = FixedIncomeReader(date_ref=date(2026, 12, 4)).read()
print(df[["INFERIDO_CODIGO_ATIVO", "INFERIDO_PRECO_UNITARIO"]].head())
```
