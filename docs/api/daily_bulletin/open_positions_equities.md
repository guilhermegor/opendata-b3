---
nav: Posições em aberto
nav_order: 25
readme_order: 21
readme: |
  [`BdiOpenPositionsEquitiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/open_positions_equities/) — as posições em aberto de futuros e opções (`OpenPositionsEquities`).
---

# **Posições em aberto — BDI**

Leitura das **posições em aberto** de derivativos listados (tabela `OpenPositionsEquities` da B3), publicada no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

Apesar do nome, a tabela traz derivativos: contratos futuros (por exemplo, agronegócio, com
posições em aberto) e opções sobre ações (posições cobertas, descobertas, bloqueadas, doadas e
tomadas). A leitura é **paginada**: 38 919 linhas em 39 páginas em 07/12/2026. O _reader_ lê até a
primeira página vazia e ordena por `TckrSymb`, único por linha (38 919 códigos distintos), para que
nenhuma linha se repita ou se perca na fronteira de uma página.

É um **contrato de coluna completa**. O layout é o glossário oficial _Posições em Aberto em
Derivativos (Listado)_ (`DerivativesOpenPositionFile`, 05/10/2023, 17 campos), conferido contra
respostas **ao vivo** de 07/12/2026.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Pregão pedido; a API não envia data (ver abaixo). |
| `TCKR_SYMB`, `ISIN`, `ASST`, `XPRTN_CD`, `SGMT_NM` | `string` | Instrumento, ISIN, ativo, código de vencimento e segmento. |
| `OPN_INTRST` | `Int64` | Posições em aberto (futuros). |
| `VARTN_OPN_INTRST` | `Int64` | Variação das posições em aberto; pode ser negativa. |
| `DSTRBTN_ID` | `Int64` | Número de distribuição. |
| `CVRD_QTY`, `TTL_BLCKD_POS`, `UCVRD_QTY`, `TTL_POS` | `Int64` | Posições cobertas, bloqueadas, descobertas e total. |
| `BRRWR_QTY`, `LNDR_QTY` | `Int64` | Posições tomadas e doadas. |
| `CUR_QTY` | `Int64` | Descrita no glossário; nula em todas as linhas lidas. |
| `LOCKED_QTY`, `UNLOCKED_QTY` | `Int64` | Contratos travados e baixados por transferência. |
| `FWD_PRIC` | `Decimal` | Preço a termo; nulo em todas as linhas lidas. |

!!! warning "Divergências em relação ao glossário"
    - O glossário tem `RptDt` como primeira coluna; a **API não envia data**. O _reader_ carimba
      `RPT_DT` com o pregão pedido, na primeira posição.
    - A API traz `LOCKED_QTY` e `UNLOCKED_QTY`, que o glossário não descreve (nulas em 98% das
      linhas; `UNLOCKED_QTY` é sempre `0`).
    - Os rótulos da API estão deslocados em uma posição (`OpnIntrst` aparece como "onde o ativo é
      negociado"); vale o glossário.
    - `CUR_QTY` e `FWD_PRIC` estão no glossário e vêm nulas em todas as linhas lidas: a fonte não
      tem valor para elas. As colunas são mantidas como a fonte as envia.

Linhas de futuros não têm os campos de opções, e vice-versa: ausências são `NA`, nunca `0`.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiOpenPositionsEquitiesReader

df = BdiOpenPositionsEquitiesReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um feriado ou fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiOpenPositionsEquitiesReader(date(2026, 12, 7), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
