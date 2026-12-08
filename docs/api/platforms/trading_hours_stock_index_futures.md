# **Horários de negociação — Índices de ações**

Leitura da segunda tabela da página _Trading hours_ > _Derivatives_ > _Indices_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursStockIndexFuturesReader` devolve os contratos sobre índices de ações (Ibovespa,
Small Cap, S&P 500 e outros, com _rollovers_ e opções), uma linha por contrato. As colunas são as
de [Taxas de câmbio](trading_hours_exchange_rate_futures.md), com as janelas de _extended hours_
(T+0) e _after-hours_ (T+1) que a leitura anterior (stpstone) descartava.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursStockIndexFuturesReader

df = TradingHoursStockIndexFuturesReader().read()
print(df[df["ticker"] == "FUT IND"].iloc[0])
```
