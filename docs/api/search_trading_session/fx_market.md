# **Câmbio — taxas praticadas e volume líquido compensado**

Leitura dos arquivos `CT{aammdd}` e `CV{aammdd}` da Pesquisa por Pregão.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`FxMarketTradedRatesReader` (`CT`) e `FxMarketNetSettledVolumeReader` (`CV`) baixam o arquivo do
pregão de `date_ref` (um ZIP com outro ZIP e um texto de largura fixa, sem cabeçalho) e devolvem
um `DataFrame` tipado e com proveniência. As posições vêm dos layouts da B3 "Layout Mercado de
Câmbio" (`Ctaammdd.xls` e `Cvaammdd.xls`). Nada baixado é executado.

Taxas (`RATE_MAX`, `RATE_MIN`, `RATE_AVG`, `OPENING_RATE`) têm 4 casas implícitas;
`SCENARIO_CODE`, `CONTRACTED_USD`, `CONTRACTED_BRL`, `NET_SETTLED_USD` e `NET_SETTLED_BRL`, 2.
Todos são devolvidos como `Decimal` exato. `CONTRACTED_COUNT` é `Int64` e as datas são `date`.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import (
    FxMarketNetSettledVolumeReader,
    FxMarketTradedRatesReader,
)

df_rates = FxMarketTradedRatesReader(date_ref=date(2026, 12, 7)).read()
df_volume = FxMarketNetSettledVolumeReader(date_ref=date(2026, 12, 7)).read()
```
