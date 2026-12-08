# **Horários de negociação — Balcão organizado**

Leitura da tabela da página _Horário de negociação_ > _Balcão organizado_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursOtcReader` devolve a linha `Todos os ativos` do mercado de balcão organizado, com
início e fim de cada janela: cancelamento de ofertas, pré-abertura, negociação, exercício de
opções (antes e no vencimento), _call_ de fechamento, cancelamento do _call_ e negociação do
_after-market_. São 19 colunas de dados e `notes`.

Os nomes de coluna são em en-US (`trading_start`, `exercise_at_expiry_holder_end`,
`after_market_trading_end`, …). O cabeçalho tem quatro níveis; o _reader_ o confere contra o texto
da página. A página usa `-` (hífen) onde a de ações usa `–`; os dois viram `NA`.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursOtcReader

df = TradingHoursOtcReader().read()
print(df.iloc[0])
```
