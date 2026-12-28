---
nav: Negócios consolidados de ações
readme: |
  [`BdiEquitiesConsolidatedTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/equities_consolidated_trades/) — os negócios consolidados do resumo de ações (`ConsolidatedTradesEquities`), com os exercícios de opções e as melhores ofertas.
---

# **Negócios consolidados do pregão, ações — BDI**

Leitura da tabela `ConsolidatedTradesEquities` do Boletim Diário do Pregão, _Negócios consolidados
do pregão_, na seção _Resumo de ações_.

> **Veja também:** [Visão geral da seção BDI](index.md) ·
> [Arquivo de negócios do pregão](consolidated_trades.md) ·
> [Pregão não regular, ações](equities_consolidated_trades_after_mkt.md) · [Uso](../../usage.md).

---

## Descrição

`BdiEquitiesConsolidatedTradesReader` devolve **uma linha por instrumento** da sessão: ações, BDRs,
fundos, renda fixa a termo, opções sobre ações e os exercícios de opções. A tabela é paginada
(5 871 linhas em 6 páginas em 18/12/2026), lida até a primeira página vazia e ordenada por
`TckrSymb`, que é único por linha.

## Colunas

O contrato é de **coluna completa**: são as 22 colunas da tabela. As definições vêm do glossário
[`TradeInformationConsolidatedFileV3_PT.pdf`](https://www.b3.com.br/data/files/F8/42/7A/61/FEC4A8103234E0A8AC094EA8/TradeInformationConsolidatedFileV3_PT.pdf)
(versão 3, 15/05/2023); onde o glossário não nomeia a coluna, vale o rótulo da tabela.

| Coluna | Tipo | Definição | Origem |
|--------|------|-----------|--------|
| `RPT_DT` | `date` | Data de referência da informação. | glossário |
| `TCKR_SYMB` | `str` | Código do instrumento negociado. | glossário |
| `ISIN` | `str` | Código ISIN do ativo. | glossário |
| `SGMT_NM` | `str` | Nome do segmento. | glossário |
| `MKT` | `str` | Código identificador do mercado. A tabela da B3 não exibe a coluna, mas a envia. | rótulo |
| `OPEN_PRIC` | `Decimal` | Preço de abertura. | rótulo |
| `MIN_PRIC` | `Decimal` | Preço mínimo do dia. | glossário |
| `MAX_PRIC` | `Decimal` | Preço máximo do dia. | glossário |
| `TRAD_AVRG_PRIC` | `Decimal` | Preço médio dos negócios do dia. | glossário |
| `LAST_PRIC` | `Decimal` | Preço de fechamento do dia. | glossário |
| `OSC` | `Decimal` | Oscilação. | rótulo |
| `ADJSTD_QT` | `Decimal` | Cotação de ajuste (futuro) e opções com ajustes. | glossário |
| `ADJSTD_QT_TAX` | `Decimal` | Cotação de ajuste, em taxa. | glossário |
| `PRVS_ADJSTD_QT` | `Decimal` | Ajuste do dia anterior. | rótulo |
| `REF_PRIC` | `Decimal` | Preço de referência. | glossário |
| `VARTN_PTS` | `Decimal` | Variação em pontos. | rótulo |
| `ADJSTD_VAL_CTRCT` | `Decimal` | Valor do ajuste por contrato. | rótulo |
| `BEST_BID_PRIC` | `Decimal` | Melhor oferta de compra. | rótulo |
| `BEST_ASK_PRIC` | `Decimal` | Melhor oferta de venda. | rótulo |
| `TRAD_QTY` | `Int64` | Quantidade de negócios no dia. | glossário |
| `FIN_INSTRM_QTY` | `Int64` | Quantidade de contratos/títulos negociados no dia. | glossário |
| `NTL_FIN_VOL` | `Decimal` | Volume financeiro negociado no dia, em R$. | glossário |

### O código de mercado

`MKT` traz texto (`EQUITY-CASH`, `EQUITY-DERIVATE`, `FIXED INCOME`) ou um código numérico sem
rótulo da B3:

- `12`: exercício de opções (`012` no _layout_ das cotações históricas da B3); o código do
  instrumento termina em `E` (`ABEVL131W4E`).
- `17`: a B3 não publica o significado nesta tabela; o código do instrumento termina em `L`
  (`ODAP3L`).

## O que só existe aqui

Comparada ao [`BdiConsolidatedTradesReader`](consolidated_trades.md), que lê o **arquivo**
`TradeInformationConsolidatedFile`:

- **Só na tabela**: os exercícios de opções (1 789 das 5 871 linhas em 18/12/2026, 200 das 2 231
  em 23/12/2026), as linhas de mercado `17` e 2 linhas à vista em 18/12/2026.
- **Só no arquivo**: os demais mercados listados (derivativos financeiros e do agronegócio, entre
  outros).
- **Nas duas**: as demais linhas. O arquivo não tem as colunas `MKT`, `OPEN_PRIC`,
  `PRVS_ADJSTD_QT`, `VARTN_PTS`, `ADJSTD_VAL_CTRCT`, `BEST_BID_PRIC` e `BEST_ASK_PRIC`; a tabela
  chama de `OSC` o `OSCN_PCTG` do arquivo.

### Valores que diferem nas linhas comuns

Em quatro das seis sessões medidas, preços, quantidades e volume coincidiram. Nas outras duas:

| Sessão | Séries de opções sem negócio no arquivo e com negócio na tabela | Instrumentos em que `FIN_INSTRM_QTY` = arquivo + [pregão não regular](equities_consolidated_trades_after_mkt.md) |
|--------|------|------|
| 18/12/2026 | 681 | 427 de 427 |
| 23/12/2026 | 20 | 323 de 323 |

Nesses instrumentos do pregão não regular, `NTL_FIN_VOL` é igual ao do arquivo, embora a
quantidade não seja, e o `TRAD_AVRG_PRIC` difere em 47 deles em 18/12 e em 19 em 23/12. A biblioteca entrega o que cada fonte publica, sem conciliar.

## Medições

Sessões ao vivo, lidas em 28/12/2026. O total de linhas é igual à contagem da própria API, e o
conjunto de linhas é o mesmo com páginas de 1000 e de 700.

| Sessão | Linhas | Sem negócio | `MKT` `12` | `MKT` `17` |
|--------|--------|-------------|------------|------------|
| 08/12/2026 | 2 478 | 520 | 1 | 0 |
| 10/12/2026 | 1 871 | 0 | 11 | 1 |
| 15/12/2026 | 2 118 | 225 | 2 | 1 |
| 18/12/2026 | 5 871 | 1 547 | 1 789 | 0 |
| 22/12/2026 | 1 860 | 0 | 5 | 2 |
| 23/12/2026 | 2 231 | 166 | 200 | 0 |

- `TCKR_SYMB` é único em cada sessão; `ISIN` + `MKT` não é.
- `ADJSTD_QT`, `ADJSTD_QT_TAX`, `PRVS_ADJSTD_QT`, `VARTN_PTS` e `ADJSTD_VAL_CTRCT` chegaram
  **nulas em todas as 16 429 linhas**: são colunas de ajuste, que esta tabela envia vazias. Ficam
  tipadas como `Decimal`.
- Nunca nulas: `RPT_DT`, `TCKR_SYMB`, `ISIN`, `SGMT_NM` e `MKT`. Nulos nas 16 429 linhas:
  `OPEN_PRIC`, `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`, `LAST_PRIC`, `TRAD_QTY` e
  `FIN_INSTRM_QTY` em 2 458, `NTL_FIN_VOL` em 2 461, `OSC` em 2 488, `BEST_BID_PRIC` em
  4 776, `BEST_ASK_PRIC` em 5 744 e `REF_PRIC` em 13 121.
- Preços e volume chegam com até 4 casas decimais.
- Sem pregão (25 e 26/12/2026), o resultado é um `DataFrame` vazio.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiEquitiesConsolidatedTradesReader

df = BdiEquitiesConsolidatedTradesReader(date(2026, 12, 18)).read()
exercicios = df.loc[df["MKT"] == "12", ["TCKR_SYMB", "LAST_PRIC", "FIN_INSTRM_QTY"]]
print(exercicios.head())
```

`date_ref` é **obrigatório**; a B3 mantém uma janela curta de datas (cerca de 21 dias).
