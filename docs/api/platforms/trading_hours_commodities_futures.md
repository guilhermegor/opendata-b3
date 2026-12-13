---
nav: "Horários — Commodities"
nav_order: 4
---

# **Horários de negociação — Commodities**

Leitura da tabela da página _Horário de negociação_ > _Derivativos_ > _Commodities_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursCommoditiesFuturesReader` devolve **uma linha por contrato** (futuros, _rollovers_ e
opções de café, boi gordo, etanol, milho, ouro e outros).

| Coluna | Conteúdo |
|--------|----------|
| `CONTRATO` | Nome do contrato |
| `CODIGO` | Código (`FUT ICF`, `OPF GLD`) |
| `NEGOCIACAO_NORMAL_INICIO` / `_FIM` | Negociação normal |
| `NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO` / `_FIM` | _After-hours_ (pregão D+1) |
| `INFERIDO_NOTAS_DE_RODAPE` | Marcadores de rodapé por célula (`NEGOCIACAO_NORMAL_INICIO:1`); não existe na página |

!!! note "O _after-hours_ (D+1) faz parte do contrato"
    A leitura anterior (stpstone) tinha quatro colunas e descartava o par de _after-hours_.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursCommoditiesFuturesReader

df = TradingHoursCommoditiesFuturesReader().read()
print(df[df["CODIGO"] == "FUT ICF"].iloc[0])
```
