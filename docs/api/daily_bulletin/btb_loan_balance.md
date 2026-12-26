---
nav: Empréstimos registrados de BTB
nav_order: 2
readme_order: 4
readme: |
  [`BdiBtbLoanBalanceReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_loan_balance/) — o resumo diário dos empréstimos de ativos registrados (`BTBLoanBalance`).
---

# **Empréstimos registrados de empréstimo de ativos — BDI**

Leitura do resumo diário dos contratos de **empréstimo de ativos** registrados ou renovados
manualmente (banco de títulos, "BTB"; tabela `BTBLoanBalance` da B3), publicado no Boletim Diário
do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiBtbLoanBalanceReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma linha por
instrumento e mercado: número de contratos, quantidade de ativos, volume financeiro e as taxas de
doador e tomador.

O endpoint é **paginado de verdade**: uma sessão ocupa várias páginas de 1 000 linhas (cinco em
04/12/2026) e o _reader_ lê até a primeira página vazia.

A B3 ordena só pelo ticker, e linhas empatadas trocam de lugar entre requisições: na fronteira
entre páginas uma linha pode se repetir e outra sumir (em 04/12/2026, `SNCI11` e `BMMT11`). Por isso
o _reader_ pede a ordem `TckrSymb,Market` (`?sort=`), única por linha.

É um **contrato de coluna completa**: as 17 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. Os nomes foram confirmados contra uma resposta **ao
vivo** e o glossário _Empréstimos de Ativos – Empréstimos Registrados (BDI)_ (versão 2, 22/02/2024).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data do relatório (oculta na UI da B3, mas enviada no _payload_). |
| `DT_REF` | `date` | Data do pregão. |
| `TCKR_SYMB` | `str` | Código do instrumento. |
| `ISIN` | `str` | Código ISIN. |
| `COMPANY` | `str` | Empresa ou fundo. |
| `MARKET` | `str` | Mercado: `Registro`, `Neg. Eletrônica D+0`, `Neg. Eletrônica D+1` ou `ETF Renda Fixa`. |
| `QTY_CTRCTS_DAY` | `Int64` | Número de contratos. |
| `VAL_CTRCTS_DAY` | `Int64` | Quantidade de ativos (apesar do nome na fonte). |
| `DNR_MIN_RATE` | `Decimal` | Taxa mínima como doador. |
| `DNR_AVRG_RATE` | `Decimal` | Taxa média ponderada como doador (metodologia MTO). |
| `DNR_MAX_RATE` | `Decimal` | Taxa máxima como doador. |
| `TKR_MIN_RATE` | `Decimal` | Taxa mínima como tomador. |
| `TKR_AVRG_RATE` | `Decimal` | Taxa média ponderada como tomador (metodologia MTO). |
| `TKR_MAX_RATE` | `Decimal` | Taxa máxima como tomador. |
| `BRLVALUE` | `Decimal` | Volume financeiro em R$. |
| `DNR` | `str` | Cabeçalho do grupo "Taxa doador" da tabela da B3: sempre nulo. |
| `TKR` | `str` | Cabeçalho do grupo "Taxa tomador" da tabela da B3: sempre nulo. |

`DNR` e `TKR` não carregam dados: são os cabeçalhos dos dois grupos de colunas de taxa. Ficam no
`DataFrame` porque a fonte os envia, tipados como texto.

O glossário lista o "Valor em R$" antes das seis taxas; a API envia `BRLVALUE` depois delas. Como
o acesso é por nome de coluna, a ordem não altera nenhum valor.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiBtbLoanBalanceReader

df = BdiBtbLoanBalanceReader(date(2026, 12, 4)).read()
print(df[["TCKR_SYMB", "MARKET", "QTY_CTRCTS_DAY", "BRLVALUE"]].head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Maiores volumes financeiros

`BRLVALUE` é um `Decimal` exato, seguro para ordenar e somar:

```python
top = df.sort_values("BRLVALUE", ascending=False).head(10)
print(top[["TCKR_SYMB", "MARKET", "BRLVALUE"]])
```

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiBtbLoanBalanceReader(
    date(2026, 12, 4), path_raw=Path("/data/bronze/b3")
).read()
```
