---
nav: "Horários — Taxas de câmbio"
nav_order: 6
---

# **Horários de negociação — Taxas de câmbio**

Leitura da tabela da página _Horário de negociação_ > _Derivativos_ > _Câmbio e Dólar Pronto_.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursExchangeRateFuturesReader` devolve **uma linha por contrato** (dólar e demais moedas,
_rollovers_, opções). O cabeçalho tem dois níveis e 11 colunas de horário, o mesmo das páginas de
índices e de taxas de juros:

`NEGOCIACAO_NORMAL_INICIO` / `_FIM`, `CANCELAMENTO_DE_OFERTAS_INICIO` / `_FIM`,
`CALL_ELETRONICO_INICIO`, `CANCELAMENTO_DE_OFERTAS_INICIO_2` / `_FIM_2` (o cancelamento depois do
_call_ eletrônico: a página imprime o mesmo rótulo duas vezes e a segunda ocorrência leva o sufixo
`_2`), `NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO` / `_FIM` (D+0),
`NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO` / `_FIM` (D+1), mais `CONTRATO`, `CODIGO` e
`INFERIDO_NOTAS_DE_RODAPE`.

Algumas linhas de _rollover_ não têm código na página; `CODIGO` é então `NA`. Na coleta de
08/12/2026 as janelas de _extended hours_ e _after-hours_ desta página estavam todas com `-` (`NA`);
as colunas continuam no contrato.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursExchangeRateFuturesReader

df = TradingHoursExchangeRateFuturesReader().read()
print(df[df["CODIGO"] == "FUT DOL"].iloc[0])
```
