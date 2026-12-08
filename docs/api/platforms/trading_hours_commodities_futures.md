# **Horários de negociação — Commodities**

Leitura da tabela da página _Trading hours_ > _Derivatives_ > _Commodities_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursCommoditiesFuturesReader` devolve **uma linha por contrato** (futuros, _rollovers_ e
opções de café, boi gordo, etanol, milho, ouro e outros).

| Coluna | Conteúdo |
|--------|----------|
| `contract` | Nome do contrato |
| `ticker` | Código (`FUT ICF`, `OPF GLD`) |
| `regular_opening` / `regular_closing` | Horário regular |
| `after_hours_opening` / `after_hours_closing` | _After-hours_ (T+1) |
| `notes` | Marcadores de rodapé por célula (`regular_opening:1`) |

!!! note "O _after-hours_ (T+1) faz parte do contrato"
    A leitura anterior (stpstone) tinha quatro colunas e descartava o par de _after-hours_.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursCommoditiesFuturesReader

df = TradingHoursCommoditiesFuturesReader().read()
print(df[df["ticker"] == "FUT ICF"].iloc[0])
```
