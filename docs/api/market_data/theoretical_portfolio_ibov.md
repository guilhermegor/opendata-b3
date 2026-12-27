---
nav: Carteira teórica do Ibovespa
nav_order: 1
---

# **Carteira teórica do Ibovespa**

Leitura da carteira teórica vigente do **Ibovespa** (`index=IBOV`), do endpoint
`indexProxy/indexCall/GetPortfolioDay` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

---

## Descrição

`IbovTheoreticalPortfolioReader` devolve um `DataFrame` tipado com **uma linha por ativo** (76 em
08/12/2026). A B3 não publica glossário para este endpoint: o contrato é o próprio JSON, conferido
ao vivo em 08/12/2026, e cada coluna é a chave do JSON em `UPPER_SNAKE`.
Os pesos e o redutor são `Decimal` exato; quantidades são `Int64`.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `DATE` | `date` | Data da carteira (`header.date`, `dd/mm/aa`). |
| `INFERIDO_INDICE` | `str` | Código do índice enviado à B3; não vem na resposta. |
| `COD` | `str` | Código de negociação (`cod`). |
| `ASSET` | `str` | Nome de pregão (`asset`). |
| `TYPE` | `str` | Espécie e segmento (`type`); espaços de largura fixa colapsados. |
| `PART` | `Decimal` | Participação em %, três casas, como publicada. |
| `PART_ACUM` | `Decimal` | Participação acumulada (`partAcum`); sempre nula hoje. |
| `THEORICAL_QTY` | `Int64` | Quantidade teórica (`theoricalQty`, grafia da B3). |
| `SEGMENT` | `str` | Segmento (`segment`); sempre nulo hoje. |
| `HEADER_THEORICAL_QTY` | `Int64` | Quantidade teórica total (`header.theoricalQty`), repetida em cada linha. |
| `REDUCTOR` | `Decimal` | Redutor (`header.reductor`), oito casas, repetido em cada linha. |

O contrato é um **subconjunto**: exige as colunas que toda linha traz. Um campo desconhecido numa
linha faz o _reader_ falhar com `ValueError`.

---

## Exemplos

```python
from opendata_b3.market_data import IbovTheoreticalPortfolioReader

df = IbovTheoreticalPortfolioReader().read()
print(df[["DATE", "COD", "PART"]].head())
```

Para guardar o JSON bruto de cada página (camada _bronze_):

```python
from pathlib import Path

df = IbovTheoreticalPortfolioReader(path_raw=Path("/data/bronze/b3")).read()
```
