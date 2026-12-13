---
nav: "Horários — Índices de preços"
nav_order: 7
---

# **Horários de negociação — Índices de preços**

Leitura da primeira tabela da página _Horário de negociação_ > _Derivativos_ > _Índices_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursPmiFutureReader` devolve os contratos ligados a índices de preços: `FUT DAP` (cupom
de IPCA), `FUT DAF` e `FUT DAI` (operações estruturadas sobre o DAP). As colunas são as de
[Taxas de câmbio](trading_hours_exchange_rate_futures.md): horário regular, cancelamentos de
ofertas, chamada eletrônica, _extended hours_ (D+0) e _after-hours_ (D+1), mais `INFERIDO_NOTAS_DE_RODAPE`.

Na coleta de 08/12/2026 o DAP tem janela de _extended hours_ preenchida (`17:20(1)` a `18:00`).

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursPmiFutureReader

df = TradingHoursPmiFutureReader().read()
print(df[["CODIGO", "NEGOCIACAO_NORMAL_INICIO", "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO", "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_FIM"]])
```
