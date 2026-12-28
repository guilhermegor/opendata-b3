---
nav: Negócios do after-market de ações
readme: |
  [`BdiEquitiesConsolidatedTradesAfterMktReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/equities_consolidated_trades_after_mkt/) — os negócios do pregão não regular do resumo de ações (`ConsolidatedTradesRVAfter`): preço médio, quantidade e volume financeiro por instrumento.
---

# **Negócios do pregão não regular, ações — BDI**

Leitura da tabela `ConsolidatedTradesRVAfter` do Boletim Diário do Pregão, _Negócios consolidados
do pregão não regular_, na seção _Resumo de ações_.

> **Veja também:** [Visão geral da seção BDI](index.md) ·
> [Arquivo de negócios do after-market](consolidated_trades_after_mkt.md) · [Uso](../../usage.md).

---

## Descrição

`BdiEquitiesConsolidatedTradesAfterMktReader` devolve **uma linha por instrumento** negociado no
pregão não regular. A tabela é lida até a primeira página vazia, ordenada por `TckrSymb`, que é
único por linha.

## Colunas

O contrato é de **coluna completa**: são as 8 colunas da tabela. As definições vêm do glossário
[`TradeInformationConsolidatedAfterHoursFileV3_PT.pdf`](https://www.b3.com.br/data/files/96/42/37/61/FEC4A8103234E0A8AC094EA8/TradeInformationConsolidatedAfterHoursFileV3_PT.pdf)
(versão 3, 15/05/2023); onde o glossário não nomeia a coluna, vale o rótulo da tabela.

| Coluna | Tipo | Definição | Origem |
|--------|------|-----------|--------|
| `RPT_DT` | `date` | Data de referência da informação. | glossário |
| `TCKR_SYMB` | `str` | Código do instrumento negociado. | glossário |
| `ISIN` | `str` | Código ISIN do ativo. | glossário |
| `SGMT_NM` | `str` | Nome do segmento (`CASH`, `ODD LOT`, `FORWARD`). | glossário |
| `MKT` | `str` | Código identificador do mercado (`EQUITY-CASH`, `FIXED INCOME`). A tabela da B3 não exibe a coluna, mas a envia. | rótulo |
| `TRAD_AVRG_PRIC` | `Decimal` | Preço médio dos negócios. | glossário |
| `FIN_INSTRM_QTY` | `Int64` | Quantidade de contratos/títulos negociados. | glossário |
| `NTL_FIN_VOL` | `Decimal` | Volume financeiro, em R$. | glossário |

## O que só existe aqui

O [`BdiConsolidatedTradesAfterMktReader`](consolidated_trades_after_mkt.md) lê o **arquivo**
`TradeInformationConsolidatedAfterHoursFile`, que nas sessões medidas traz só o segmento
`AGRIBUSINESS`. Esta tabela traz ações, BDRs, fundos e renda fixa a termo: **nenhum** instrumento
apareceu nas duas fontes. A tabela não tem os preços mínimo, máximo e de fechamento, a oscilação,
os ajustes nem a quantidade de negócios do arquivo.

## Medições

Sessões ao vivo, lidas em 28/12/2026. O total de linhas é igual à contagem da própria API, e o
conjunto de linhas é o mesmo com páginas de 1000 e de 700.

| Sessão | Linhas | No arquivo do after-market | Nas duas fontes |
|--------|--------|----------------------------|-----------------|
| 08/12/2026 | 36 | 53 | 0 |
| 10/12/2026 | 29 | 53 | 0 |
| 15/12/2026 | 30 | 54 | 0 |
| 18/12/2026 | 429 | 55 | 0 |
| 22/12/2026 | 27 | 55 | 0 |
| 23/12/2026 | 323 | 55 | 0 |

- Todo instrumento desta tabela estava também na [tabela do pregão](equities_consolidated_trades.md).
- `TCKR_SYMB` é único em cada sessão; `ISIN` + `MKT` não é (o fracionário repete o ISIN).
- Nenhuma coluna teve valor nulo nas 874 linhas.
- `TRAD_AVRG_PRIC` chega com até 17 casas decimais (`23.68285714285714`); o valor é preservado
  como veio, sem arredondamento.
- Sem pregão (25 e 26/12/2026), o resultado é um `DataFrame` vazio.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiEquitiesConsolidatedTradesAfterMktReader

df = BdiEquitiesConsolidatedTradesAfterMktReader(date(2026, 12, 23)).read()
print(df[["TCKR_SYMB", "TRAD_AVRG_PRIC", "FIN_INSTRM_QTY", "NTL_FIN_VOL"]].head())
```

`date_ref` é **obrigatório**; a B3 mantém uma janela curta de datas (cerca de 21 dias).
