---
nav: "Câmbio"
nav_order: 28
readme_order: 21
readme: |
  [`FxMarketTradedRatesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/fx_market/) e `FxMarketNetSettledVolumeReader` — câmbio: taxas praticadas, parâmetros de abertura e operações contratadas (`CT{aammdd}`) e volume líquido compensado (`CV{aammdd}`), com as colunas nomeadas como nos layouts da B3.
---

# **Câmbio — taxas praticadas e volume líquido compensado**

Leitura dos arquivos `CT{aammdd}` e `CV{aammdd}` da Pesquisa por Pregão.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`FxMarketTradedRatesReader` (`CT`) e `FxMarketNetSettledVolumeReader` (`CV`) baixam o arquivo do
pregão de `date_ref` (um ZIP que contém outro ZIP, e este um texto de largura fixa, sem cabeçalho) e devolvem
um `DataFrame` tipado e com proveniência. As posições vêm dos layouts da B3 "Layout Mercado de
Câmbio" (`Ctaammdd.xls` e `Cvaammdd.xls`). Nada baixado é executado.

Taxas (`TAXA_PRATICADA_MAXIMA`, `TAXA_PRATICADA_MINIMA`, `TAXA_PRATICADA_MEDIA`, `TAXA_DE_ABERTURA`) têm 4 casas implícitas;
`CODIGO_DO_CENARIO`, `VALOR_DAS_OPERACOES_CONTRATADAS_EM_US`, `VALOR_DAS_OPERACOES_CONTRATADAS_EM_R`, `VALOR_LIQUIDO_COMPENSADO_EM_US` e `VALOR_LIQUIDO_COMPENSADO_EM_R`, 2.
Todos são devolvidos como `Decimal` exato. `NUMERO_DE_OPERACOES_CONTRATADAS` é `Int64` e as datas são `date`.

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
