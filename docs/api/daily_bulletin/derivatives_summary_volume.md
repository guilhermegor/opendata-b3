---
nav: Resumo de derivativos
nav_order: 32
readme_order: 2
readme: |
  [`BdiDerivativesSummaryVolumeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_summary_volume/) — os contratos de derivativos negociados no pregão e as médias diárias do mês, trimestre, semestre e ano, com e sem minis (`DailyAverageDerivatives2`).
---

# **Resumo de derivativos — BDI**

Leitura do resumo de **derivativos** (tabela `DailyAverageDerivatives2` da B3), publicado no
Boletim Diário do Pregão: os contratos negociados no pregão e as médias diárias do mês, do
trimestre, do semestre e do ano — cada um com o período anterior —, com e sem minicontratos.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesSummaryVolumeReader` baixa a tabela do pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma
linha por período.

A tabela tem 9 linhas (10/12/2026) e cabe em **uma página**. Pedir a página 2 não encerra a
leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ lê só a primeira.

É um **contrato de coluna completa**: as 4 colunas da fonte são fixadas em ordem
(`bool_full_column=True`). A B3 não publica glossário para esta tabela: o **layout foi inferido do
_payload_ ao vivo** (10/12/2026). Cada linha traz ainda um 5º valor sem coluna, sempre nulo, que
o _reader_ descarta. Os nomes de campo são mantidos como a fonte envia, mesmo onde o rótulo
(`friendlyNamePt`) difere — `TCKR_SYMB` é rotulado "Período".

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Período ("Período"): `Dia`, `Mês`, `Mês anterior`, `Trimestre`, `Trimestre anterior`, `Semestre`, `Semestre anterior`, `Ano`, `Ano anterior`. |
| `TOTAL_WITH_MINIS` | `Decimal` | Contratos negociados, com minicontratos ("Total com minis"). |
| `TOTAL_NO_MINIS` | `Decimal` | Contratos negociados, sem minicontratos ("Total sem minis"). |
| `COL_ORDER` | `Int64` | Ordem da linha na tabela; **chave única** (1 a 9). |

Na linha `Dia` os totais são inteiros: `TOTAL_NO_MINIS` coincide com os contratos negociados da
linha `TOTAL GERAL SEM MÍNIS` do resumo das operações (`DerivativesOperation2`). Nas demais linhas
são médias diárias, com parte fracionária; por isso as duas colunas são `Decimal`, lidas do texto
da fonte, sem passar por `float`.

Nenhuma coluna da fonte vem toda nula em 10/12/2026. O 5º valor, sem nome, é sempre nulo e é
descartado.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesSummaryVolumeReader

df = BdiDerivativesSummaryVolumeReader(date(2026, 12, 10)).read()
print(df[["TCKR_SYMB", "TOTAL_WITH_MINIS", "TOTAL_NO_MINIS"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesSummaryVolumeReader(
    date(2026, 12, 10), path_raw=Path("/data/bronze/b3")
).read()
```
