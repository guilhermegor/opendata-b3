---
nav: Negociações compromissadas
nav_order: 30
readme_order: 32
readme: |
  [`BdiRepurchaseDealingsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/repurchase_dealings/) — as negociações compromissadas de renda fixa (`RepurchaseDealings`).
---

# **Negociações compromissadas — BDI**

Leitura das **negociações compromissadas** de renda fixa registradas na plataforma NoMe da B3
(tabela `RepurchaseDealings`), publicadas no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

!!! warning "Sem data nova desde 11/11/2026"
    Consultada em 27/12/2026, a B3 não tinha dados de 12/11 a 23/12/2026 nesta tabela; a última
    data com linhas era **11/11/2026**. Uma data sem dados devolve um `DataFrame` vazio.

---

## Descrição

`BdiRepurchaseDealingsReader` baixa a tabela da data de referência, valida o **contrato** de
colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame`
com uma linha por tipo de instrumento: prazo médio, financeiro médio, número de negociações e
volume financeiro.

O glossário cobre os instrumentos CCB, CDCA, CPR, CRA, CRI, DEB, LCA, LCI, LF e NC, e só conta
negociações finalizadas, de compra e venda prefixada ou pós-fixada.

O endpoint pagina, mas esta tabela nunca enche uma página: uma data tem no máximo uma linha por
tipo de instrumento (10 linhas, e 8 em 11/11/2026). Por isso o _reader_ lê uma página só e não pede
ordenação. As 1 701 linhas das 228 datas medidas são únicas por data de referência e instrumento.

É um **contrato de coluna completa**: as 6 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. Os nomes foram confirmados contra uma resposta **ao
vivo** e o glossário _Negociações compromissadas (Balcão)_ (primeira versão, 15/12/2025). Nenhuma
coluna é nula em nenhuma das 1 701 linhas.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data referência: o dia em que os negócios ocorreram. |
| `TCKR_SYMB` | `str` | Instrumento financeiro: o código do tipo (`CCB`, `CDCA`, `CPR`, `CRA`, `CRI`, `DEB`, `LCA`, `LCI`, `LF`, `NC`), apesar do nome na fonte. |
| `AVERAGE_TERM` | `Int64` | Prazo médio: dias entre o registro e o compromisso. |
| `AVERAGE_FINANCIAL` | `Decimal` | Financeiro médio: valor médio das operações, em R$. |
| `NUMBER_OF_DEALINGS` | `Int64` | Número de negociações efetuadas. |
| `FINANCIAL_VALUE` | `Decimal` | Volume financeiro: valor total das negociações, em R$. |

O glossário descreve os quatro campos numéricos como "campo alfanumérico"; a API os envia como
números, e o _reader_ os tipa como tais.

O glossário descreve um arquivo CSV diário com os dados do dia anterior (D-1). Os dados começam em
12/12/2025 e, em 27/12/2026, a última data servida continuava sendo 11/11/2026 (8 linhas): as datas de
12/11 a 23/12/2026 vinham vazias, e a tabela seguia no índice da B3.

---

## Exemplos

### Ler uma data

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiRepurchaseDealingsReader

df = BdiRepurchaseDealingsReader(date(2026, 11, 11)).read()
print(df[["TCKR_SYMB", "AVERAGE_TERM", "NUMBER_OF_DEALINGS", "FINANCIAL_VALUE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. Uma data sem negociações
devolve um `DataFrame` vazio.

### Volume por instrumento

`FINANCIAL_VALUE` é um `Decimal` exato, seguro para ordenar e somar:

```python
top = df.sort_values("FINANCIAL_VALUE", ascending=False)
print(top[["TCKR_SYMB", "FINANCIAL_VALUE"]])
print(sum(df["FINANCIAL_VALUE"]))
```

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiRepurchaseDealingsReader(
    date(2026, 11, 11), path_raw=Path("/data/bronze/b3")
).read()
```
