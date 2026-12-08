# **Carteira teórica do Ibovespa**

Leitura da carteira teórica vigente do **Ibovespa** (`index=IBOV`), do endpoint
`indexProxy/indexCall/GetPortfolioDay` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

---

## Descrição

`IbovTheoreticalPortfolioReader` devolve um `DataFrame` tipado com **uma linha por ativo** (76 em
08/12/2026). A B3 não publica glossário para este endpoint: o contrato é o próprio JSON, conferido
ao vivo em 08/12/2026. Os pesos e o redutor são `Decimal` exato; quantidades são `Int64`.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data da carteira (`header.date`, `dd/mm/aa`). |
| `INDX_CD` | `str` | Código do índice enviado à B3. |
| `TCKR_SYMB` | `str` | Código de negociação (`cod`). |
| `ASST_NM` | `str` | Nome de pregão (`asset`). |
| `SHR_TP` | `str` | Espécie e segmento (`type`); espaços de largura fixa colapsados. |
| `PART_PCT` | `Decimal` | Participação em %, três casas, como publicada. |
| `PART_ACCUM_PCT` | `Decimal` | Participação acumulada; sempre nula hoje. |
| `THRTCL_QTY` | `Int64` | Quantidade teórica. |
| `SGMT` | `str` | Segmento; sempre nulo hoje. |
| `TTL_THRTCL_QTY` | `Int64` | Quantidade teórica total (`header`), repetida em cada linha. |
| `RDCTR` | `Decimal` | Redutor (`header`), oito casas, repetido em cada linha. |

O contrato é um **subconjunto**: exige as colunas que toda linha traz. Um campo desconhecido numa
linha faz o _reader_ falhar com `ValueError`.

---

## Exemplos

```python
from opendata_b3.market_data import IbovTheoreticalPortfolioReader

df = IbovTheoreticalPortfolioReader().read()
print(df[["RPT_DT", "TCKR_SYMB", "PART_PCT"]].head())
```

Para guardar o JSON bruto de cada página (camada _bronze_):

```python
from pathlib import Path

df = IbovTheoreticalPortfolioReader(path_raw=Path("/data/bronze/b3")).read()
```
