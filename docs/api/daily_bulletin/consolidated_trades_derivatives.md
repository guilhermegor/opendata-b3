---
nav: Negócios consolidados de derivativos
nav_order: 4
readme_order: 6
readme: |
  [`BdiConsolidatedTradesDerivativesReader` e `BdiConsolidatedTradesDerivativesAfterReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_trades_derivatives/) — os negócios consolidados de derivativos de bolsa, no pregão regular e no não regular (`ConsolidatedTradesDerivatives`, `ConsolidatedTradesDerivativesAfter`).
---

# **Negócios consolidados de derivativos — BDI**

Leitura dos negócios consolidados de **derivativos de bolsa** no pregão regular (tabela
`ConsolidatedTradesDerivatives`) e no pregão não regular (`ConsolidatedTradesDerivativesAfter`),
publicados no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiConsolidatedTradesDerivativesReader` e `BdiConsolidatedTradesDerivativesAfterReader` baixam a
tabela do pregão, validam o **contrato** de colunas, aplicam os **tipos declarados** e devolvem um
`DataFrame` com uma linha por série de derivativo. A maior parte das séries não negociou: preços,
quantidade e volume ficam nulos, e as colunas de ajuste seguem preenchidas.

O pregão regular é **paginado** (7 445 linhas em 8 páginas em 07/12/2026) e lido até a primeira
página vazia; o `TckrSymb` é único por linha e é a ordem pedida (`?sort=TckrSymb`). O não regular
cabe em uma página (53 linhas).

### Fonte separada do arquivo `TradeInformationConsolidated`

Estas tabelas são **fontes distintas** dos arquivos `TradeInformationConsolidated` e
`TradeInformationConsolidatedAfterHours` (Pesquisa por Pregão). Os valores de negócio podem
diferir levemente entre elas, porque cada uma é uma fotografia tirada em horário diferente. Em
07/12/2026, no pregão regular, `NTL_FIN_VOL` divergiu em 43 de 362 séries negociadas presentes nas
duas; no não regular as 53 linhas coincidiram em tudo.

## Colunas

Colunas conferidas contra a resposta **ao vivo** de 07/12/2026 e o glossário
`TradeInformationConsolidatedFileV3_PT`. Contratos de coluna completa.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data do relatório. |
| `TCKR_SYMB`, `ISIN`, `SGMT_NM` | `str` | Série, ISIN e segmento. |
| `MKT` | `str` | Texto (`FUTURE`, `OPTIONS ON FUTURE`), embora a B3 o rotule como código. |
| `OPEN_PRIC`, `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`, `LAST_PRIC` | `Decimal` | Preços do dia. |
| `OSC` | `Decimal` | Oscilação percentual (`OscnPctg` no glossário). |
| `ADJSTD_QT` | `Decimal` | Preço de ajuste. |
| `ADJSTD_QT_TAX` | `Decimal` | Só no regular. |
| `PRVS_ADJSTD_QT` | `Decimal` | Só no regular. Ajuste anterior. |
| `REF_PRIC` | `Decimal` | Só no regular. |
| `VARTN_PTS`, `ADJSTD_VAL_CTRCT` | `Decimal` | Variação em pontos e valor do ajuste por contrato. |
| `BEST_BID_PRIC`, `BEST_ASK_PRIC` | `Decimal` | Melhores ofertas. |
| `TRAD_QTY`, `FIN_INSTRM_QTY` | `Int64` | Negócios e quantidade; nulos sem negócio. |
| `NTL_FIN_VOL` | `Decimal` | Volume financeiro. |

O pregão regular tem 22 colunas; o não regular, 19 (sem `ADJSTD_QT_TAX`, `PRVS_ADJSTD_QT` e
`REF_PRIC`).

## Diferenças entre o glossário e a fonte

- `OSC` na API, `OscnPctg` no glossário.
- Colunas da API que o glossário e o arquivo não têm: `MKT`, `OPEN_PRIC`, `VARTN_PTS`,
  `ADJSTD_VAL_CTRCT`, `BEST_BID_PRIC`, `BEST_ASK_PRIC` (e `PRVS_ADJSTD_QT` no regular); todas
  mantidas.
- A tabela não regular não traz `ADJSTD_QT_TAX` e `REF_PRIC`, que o glossário lista.
- `ADJSTD_VAL_CTRCT` pode chegar com ruído de ponto flutuante da fonte (`650.3479999999998`); é
  preservado como veio.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import (
    BdiConsolidatedTradesDerivativesAfterReader,
    BdiConsolidatedTradesDerivativesReader,
)

df = BdiConsolidatedTradesDerivativesReader(date(2026, 12, 7)).read()
print(df.loc[df["TRAD_QTY"].notna(), ["TCKR_SYMB", "LAST_PRIC", "NTL_FIN_VOL"]].head())

df_after = BdiConsolidatedTradesDerivativesAfterReader(date(2026, 12, 7)).read()
```

`date_ref` é **obrigatório**; a B3 mantém uma janela curta de datas (cerca de 21 dias).
