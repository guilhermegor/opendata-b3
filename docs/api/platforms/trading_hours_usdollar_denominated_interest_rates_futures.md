---
nav: "Horários — Juros em dólar"
nav_order: 10
---

# **Horários de negociação — Taxas de juros em dólar**

Leitura da segunda tabela da página _Horário de negociação_ > _Derivativos_ > _Taxas de juros_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursUsdollarDenominatedInterestRatesFuturesReader` devolve os contratos de taxas de juros
em dólar (DDI, operações estruturadas sobre o cupom cambial e swaps, entre outros), uma linha por
contrato. As colunas são as de [Taxas de câmbio](trading_hours_exchange_rate_futures.md).

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursUsdollarDenominatedInterestRatesFuturesReader

df = TradingHoursUsdollarDenominatedInterestRatesFuturesReader().read()
print(df[df["CODIGO"] == "FUT DDI"].iloc[0])
```
