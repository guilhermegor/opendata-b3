---
nav: Renovações de BTB
nav_order: 1
readme_order: 3
readme: |
  [`BdiBtbRenewalsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_renewals/) — as renovações de contratos de empréstimo de ativos (`Renewals`).
---

# **Renovações de empréstimo de ativos — BDI**

Leitura das renovações de contratos de **empréstimo de ativos** (banco de títulos, "BTB"; tabela
`Renewals` da B3), publicadas no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiBtbRenewalsReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma linha por
renovação: instrumento, quantidade, valor financeiro, taxa de remuneração, número do negócio e
participantes doador e tomador.

O endpoint é **paginado de verdade**: uma sessão ocupa muitas páginas de 1 000 linhas (24 em
04/12/2026, 23 386 linhas) e o _reader_ lê até a primeira página vazia. Pede a ordem `TradeNumber`
(`?sort=`), única por linha, para que a fronteira entre páginas não repita nem perca linhas.

É um **contrato de coluna completa**: as 15 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado.

**Layout inferido do payload ao vivo** (pregão de 04/12/2026): a B3 não publica glossário para
esta tabela. Os nomes são os campos da própria API, em `UPPER_SNAKE_CASE`.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `DT_REF` | `date` | Data do pregão. |
| `TCKR_SYMB` | `str` | Código do instrumento. |
| `ASSET_OBJECT_ISIN` | `str` | Código ISIN do ativo objeto. |
| `BTBCONTRACT_QUANTITY` | `Int64` | Quantidade do contrato. |
| `BTBCONTRACT_FINANCIAL_VALUE` | `Decimal` | Valor financeiro do contrato. |
| `REMUNERATION_RATE_PERCENT` | `Decimal` | Taxa de remuneração (%). |
| `TRADE_NUMBER` | `Int64` | Número do negócio. |
| `MARKET_TYPE` | `str` | Mercado: `Balcão`, `ETF de Renda Fixa`, `Eletrônico D+1` ou `Eletrônico D0`. |
| `RENEWAL_TYPE` | `str` | Tipo de renovação: `Automática` ou `Manual`. |
| `LENDER_PARTICIPANT_CODE` | `Int64` | Código do participante doador. |
| `LENDER_PARTICIPANT_NAME` | `str` | Nome do participante doador. |
| `BORROWER_PARTICIPANT_CODE` | `Int64` | Código do participante tomador. |
| `BORROWER_PARTICIPANT_NAME` | `str` | Nome do participante tomador. |
| `BORROWER` | `str` | Cabeçalho do grupo "Tomador" da tabela da B3: sempre nulo. |
| `LENDER` | `str` | Cabeçalho do grupo "Doador" da tabela da B3: sempre nulo. |

`BORROWER` e `LENDER` não carregam dados: são os cabeçalhos dos dois grupos de colunas. Ficam no
`DataFrame` porque a fonte os envia, tipados como texto.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiBtbRenewalsReader

df = BdiBtbRenewalsReader(date(2026, 12, 4)).read()
print(df[["TCKR_SYMB", "RENEWAL_TYPE", "BTBCONTRACT_FINANCIAL_VALUE"]].head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Valor financeiro por tipo de renovação

`BTBCONTRACT_FINANCIAL_VALUE` é um `Decimal` exato, seguro para somar:

```python
print(df.groupby("RENEWAL_TYPE")["BTBCONTRACT_FINANCIAL_VALUE"].sum())
```

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiBtbRenewalsReader(
    date(2026, 12, 4), path_raw=Path("/data/bronze/b3")
).read()
```
