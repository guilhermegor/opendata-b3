---
nav: "Horários — Juros em reais"
nav_order: 9
---

# **Horários de negociação — Taxas de juros em reais**

Leitura da primeira tabela da página _Horário de negociação_ > _Derivativos_ > _Taxas de juros_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursRealDenominatedInterestRatesReader` devolve os contratos de taxas de juros (DI1,
TIIE, SOFR e opções de política monetária, entre outros), uma linha por contrato. As colunas são as
de [Taxas de câmbio](trading_hours_exchange_rate_futures.md).

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursRealDenominatedInterestRatesReader

df = TradingHoursRealDenominatedInterestRatesReader().read()
print(df[df["CODIGO"] == "FUT DI1"].iloc[0])
```
