# **Horários de negociação — Criptoativos**

Leitura da tabela da página _Trading hours_ > _Derivatives_ > _Cryptoassets_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursCryptoFuturesReader` devolve **uma linha por contrato** (futuros de Bitcoin, Ether e
Solana, _rollovers_ e opções). Colunas: `contract`, `ticker`, `regular_opening` / `_closing`,
`order_cancellation_opening` / `_closing`, `electronic_call_opening`,
`post_call_cancellation_opening` / `_closing`, `extended_hours_opening` / `_closing` e `notes`.

Esta página **não tem** a janela de _after-hours_ (T+1); tem a de _extended hours_ (T+0), que a
leitura anterior (stpstone) descartava.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursCryptoFuturesReader

df = TradingHoursCryptoFuturesReader().read()
print(df[["ticker", "regular_opening", "regular_closing", "extended_hours_closing"]])
```
