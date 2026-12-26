---
nav: "Horários — Criptoativos"
nav_order: 5
---

# **Horários de negociação — Criptoativos**

Leitura da tabela da página _Horário de negociação_ > _Derivativos_ > _Criptoativos_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursCryptoFuturesReader` devolve **uma linha por contrato** (futuros de Bitcoin, Ether e
Solana, _rollovers_ e opções). Colunas: `CONTRATO`, `CODIGO`, `NEGOCIACAO_NORMAL_INICIO` / `_FIM`,
`CANCELAMENTO_DE_OFERTAS_INICIO` / `_FIM`, `CALL_ELETRONICO_INICIO`,
`CANCELAMENTO_DE_OFERTAS_INICIO_2` / `_FIM_2`, `NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO` / `_FIM` e
`INFERIDO_NOTAS_DE_RODAPE`.

Esta página **não tem** a janela de _after-hours_ (D+1); tem a de _extended hours_ (D+0), que a
leitura anterior (stpstone) descartava.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursCryptoFuturesReader

df = TradingHoursCryptoFuturesReader().read()
print(df[["CODIGO", "NEGOCIACAO_NORMAL_INICIO", "NEGOCIACAO_NORMAL_FIM"]])
```
