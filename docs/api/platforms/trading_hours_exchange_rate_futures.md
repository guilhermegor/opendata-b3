# **Horários de negociação — Taxas de câmbio**

Leitura da tabela da página _Trading hours_ > _Derivatives_ > _Foreign exchange and Dollar Spot_.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursExchangeRateFuturesReader` devolve **uma linha por contrato** (dólar e demais moedas,
_rollovers_, opções). O cabeçalho tem dois níveis e 11 colunas de horário, o mesmo das páginas de
índices e de taxas de juros:

`regular_opening` / `_closing`, `order_cancellation_opening` / `_closing`,
`electronic_call_opening`, `post_call_cancellation_opening` / `_closing`,
`extended_hours_opening` / `_closing` (T+0), `after_hours_opening` / `_closing` (T+1), mais
`contract`, `ticker` e `notes`.

Algumas linhas de _rollover_ não têm código na página; `ticker` é então `NA`. Na coleta de
08/12/2026 as janelas de _extended hours_ e _after-hours_ desta página estavam todas com `-` (`NA`);
as colunas continuam no contrato.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursExchangeRateFuturesReader

df = TradingHoursExchangeRateFuturesReader().read()
print(df[df["ticker"] == "FUT DOL"].iloc[0])
```
