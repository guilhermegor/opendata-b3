# **Horários de negociação — Ações**

Leitura da primeira tabela da página _Horário de negociação_ > _Mercado de ações (Bolsa)_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursStocksReader` devolve **uma linha por mercado** (à vista e fracionário, a termo,
Grandes Lotes, opções, BDRs patrocinados e não patrocinados, ETFs de renda variável e fixa, opções
sobre índices) com o início e o fim de cada janela. O cabeçalho da página tem três níveis; o
_reader_ o achata e confere cada coluna contra o texto da própria página.

| Coluna | Janela |
|--------|--------|
| `market` | Mercado |
| `order_cancellation_start` / `_end` | Cancelamento de ofertas |
| `pre_opening_start` / `_end` | Pré-abertura |
| `trading_start` / `_end` | Negociação |
| `closing_call_start` / `_end` | Call de fechamento |
| `after_market_order_cancellation_start` / `_end` | _After-Market_: cancelamento de ofertas |
| `after_market_trading_start` / `_end` | _After-Market_: negociação |
| `after_market_closing_cancellation_start` / `_end` | _After-Market_: segundo cancelamento de ofertas |
| `notes` | Marcadores de rodapé por célula |

Todas as colunas, menos `notes`, são texto. `-` e `–` viram `NA`. O marcador de rodapé do nome do
mercado (`Mercado de opções(2)`) sai do texto e entra em `notes` como `market:2`.

!!! note "As três janelas do _After-Market_"
    A leitura anterior (stpstone) parava no _call_ de fechamento e perdia o _After-Market_. As
    três janelas fazem parte do contrato.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursStocksReader

df = TradingHoursStocksReader().read()
print(df[["market", "trading_start", "trading_end", "after_market_trading_start"]])
```
