---
nav: "Lista de instrumentos negociáveis"
nav_order: 29
readme_order: 22
readme: |
  [`TradableSecurityListReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/tradable_security_list/) — lista de instrumentos negociáveis (`SecurityList{aammdd}.zip`), com as 71 colunas do cabeçalho do CSV.
---

# **Lista de instrumentos negociáveis**

Leitura do `SecurityList{aammdd}.zip` da Pesquisa por Pregão.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`TradableSecurityListReader` baixa o arquivo do pregão de `date_ref` (um ZIP com outro ZIP, que
traz um CSV e um JSON) e lê só o CSV, com as 71 colunas do próprio cabeçalho (tags FIX). O layout
é o "Security Definition Report v1.0.1" da B3, mais as especificações UMDF, que documentam
`OptPayoutType`. Preços e multiplicadores (`StrikePrice`, `ContractMultiplier`,
`MinPriceIncrement`, `PriceDivisor`) são devolvidos como `Decimal`; as quantidades e as contagens `No*`, como `Int64`; as demais colunas, como texto.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import TradableSecurityListReader

df = TradableSecurityListReader(date_ref=date(2026, 12, 7)).read()
```
