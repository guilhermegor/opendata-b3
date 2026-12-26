---
nav: Limites diários de liquidez
nav_order: 37
readme_order: 37
readme: |
  [`DailyLiquidityLimitsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/daily_liquidity_limits/) — limites diários de liquidez por instrumento e câmara (`LD{aammdd}.zip`).
---

# **Limites diários de liquidez**

Leitura do arquivo diário de **limites de liquidez** da Pesquisa por Pregão (`LD{aammdd}.zip`),
publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`DailyLiquidityLimitsReader` baixa o `LD{aammdd}.zip`, que contém outro ZIP com o `LLD.txt`: um
arquivo separado por `;`, **sem linha de cabeçalho de colunas**. A primeira linha traz apenas a data
da sessão (`dd/mm/aaaa`); as demais são registros, um por instrumento.

O `;` no fim de cada linha é um **terminador**, não uma coluna: `BVMF;8;409606;DI1F27;1066300;`
tem cinco campos. O _reader_ o remove e **falha com `ValueError`** se uma linha tiver valor depois
do último campo documentado, não terminar em `;` ou tiver menos campos que o layout.

O layout de referência é a planilha **Layout Limites de Liquidez Diária**
([`Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx`](https://www.b3.com.br/data/files/9D/31/33/D7/416D47108F1C3B47AC094EA8/Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx)), publicada em "Layout dos arquivos" da Pesquisa por Pregão. Os nomes das colunas
vêm da migração do `stpstone` (`ID_CAMARA`, `ORIGMEM_INSTRUMENTO`,
`ID_INSTRUMENTO`, `SIMBOLO_INSTRUMENTO`, `LIMITE_LIQUIDEZ`) e a forma foi conferida contra o arquivo
real de `04/12/2026` (100.153 registros).

| Coluna | Campo | Tipo |
|--------|-------|------|
| `DATA` | Data da primeira linha, repetida em toda linha | `datetime.date` |
| `IDENTIFICACAO_DA_CAMARA` | Câmara (`BVMF` no arquivo observado) | texto |
| `ORIGEM_DO_INSTRUMENTO` | Origem do instrumento (`8` no arquivo observado) | texto |
| `IDENTIFICACAO_DO_INSTRUMENTO` | Identificação do instrumento | texto |
| `SIMBOLO_DO_INSTRUMENTO` | Símbolo do instrumento | texto |
| `LIMITE_DE_LIQUIDEZ` | Limite de liquidez (planilha: numérico `13.4`, formato `9999999999999.9999`) | `decimal.Decimal` |

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import DailyLiquidityLimitsReader

df = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
