---
nav: Prévia das carteiras de índices
nav_order: 19
readme_order: 15
readme: |
  [`BdiPreviaReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/previa/) — as prévias das carteiras teóricas dos índices da B3, em um único quadro (`Previa`).
---

# **Prévia das carteiras teóricas de índices — BDI**

Leitura da tabela `Previa` do Boletim Diário do Mercado (_Prévia das carteiras teóricas de
índices_): os ativos das prévias das novas composições das carteiras.

> **Veja também:** [Visão geral da seção BDI](index.md) ·
> [Composição das carteiras de índices](indexes_composition_portfolios_preview.md) · [Uso](../../usage.md)

---

## Descrição

A resposta é uma **árvore de dois níveis**: três prévias e, em cada uma, 34 índices. O
`BdiPreviaReader` junta tudo em um único `DataFrame`, com **uma linha por prévia, índice e ativo**.

As três prévias têm, na B3, os nomes `1ª Prévia dos Índices`, `2ª Prévia dos Índices` e
`3ª Prévia dos Índices` (é o valor de `PREVIEW`). Segundo o texto da própria tabela, são divulgadas
no primeiro dia útil do mês anterior ao de início de vigência da nova carteira, no pregão seguinte
ao dia 15 desse mês e no penúltimo dia de vigência da carteira anterior; a B3 pode antecipá-las.

Medido nos 17 pregões de 01/12/2026 a 23/12/2026:

| Pregões | Prévia com linhas | Linhas | Índices vazios | Carteiras que não somam 100 | Somas |
|---------|-------------------|--------|----------------|------------------------------|-------|
| 01/12 a 15/12 | 1ª | 2 008 | `IBEE`, `IBEP`, `IBEW`, `ITAG` | 14 das 30 | 91,8008 a 99,9994 |
| 16/12 a 23/12 | 2ª | 2 209 | `IBEE`, `IBEP`, `IBEW`, `IMOB` | 15 das 30 | 89,7852 a 99,9993 |

!!! warning "As participações não somam 100"
    "Não somar 100" é diferir em mais de 0,02 ponto. O _reader_ não confere a soma e devolve as
    linhas como a B3 as envia.

- A 3ª prévia veio vazia em todos os 17 pregões.
- A terna (`PREVIEW`, `INDEX_CODE`, `TCKR_SYMB`) não se repete e nenhuma coluna tem valor nulo.
- A tabela **não tem coluna de data**: `date_ref` é o pregão cuja resposta você leu.
- O índice chamado `IBXX` na [Composição das carteiras](indexes_composition_portfolios_preview.md)
  aparece aqui como `IBRX`.

A B3 não publica documento de colunas para esta tabela: o _layout_ é o da resposta real, aprovado
pelo dono do repositório em 26/12/2026.

| Coluna | Tipo | Rótulo da B3 |
|--------|------|--------------|
| `PREVIEW` | `string` | Criada pelo _reader_ a partir do nome do filho de 1º nível. |
| `INDEX_CODE` | `string` | Criada pelo _reader_ a partir do nome do filho de 2º nível. |
| `TCKR_SYMB` | `string` | Código IF. |
| `STOCK` | `string` | Ação. |
| `CODE_TYPE` | `string` | Tipo. |
| `QTY_THEORETICAL` | `Int64` | Quantidade teórica. |
| `STOCK_PARTICIPATION` | `Decimal` | Participação (%), dentro do índice. |

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiPreviaReader

df = BdiPreviaReader(date(2026, 12, 22)).read()
print(df[df["INDEX_CODE"] == "IBOVESPA"][["PREVIEW", "TCKR_SYMB", "STOCK_PARTICIPATION"]])
```

`date_ref` é **obrigatório**. Um pregão sem dados devolve um `DataFrame` vazio, com as colunas do
contrato.
