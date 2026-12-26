---
nav: Negócios de empréstimo de ativos
nav_order: 2
readme_order: 4
readme: |
  [`BdiBtbLoanTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_loan_trades/) — os negócios de empréstimo de ativos (`BTBTrade`).
---

# **Negócios de empréstimo de ativos — BDI**

Leitura dos **negócios** de empréstimo de ativos (banco de títulos, "BTB"; tabela `BTBTrade` da
B3), publicados no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiBtbLoanTradesReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma linha por
negócio: instrumento, quantidade, taxa de remuneração, número do negócio, mercado, data e hora de
entrada e os participantes doador e tomador.

O endpoint é **paginado de verdade**: uma sessão ocupa muitas páginas de 1 000 linhas e o _reader_
lê até a primeira página vazia. Para que a fronteira entre páginas não repita uma linha e perca
outra, o _reader_ pede a ordem `TradeId` (`?sort=`), o número do negócio.

**Fonte do layout:** a B3 não publica, até onde foi possível localizar, um glossário para esta
tabela. O **layout foi inferido do payload ao vivo** (pregão de 09/12/2026): os nomes das colunas
são os da própria API e os significados são os rótulos (`friendlyNamePt`) que a B3 envia no
cabeçalho da resposta.

É um **contrato de coluna completa**: as 15 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Código IF (instrumento). |
| `QUANTITY` | `Int64` | Quantidade. |
| `RATE` | `Decimal` | "Taxa % remuneração", na escala da fonte (por exemplo `0.0709`). A B3 não diz se é percentual ou fração: confirme antes de usar em cálculo. |
| `TRADE_ID` | `Int64` | Número do negócio. |
| `MARKET_BTB` | `str` | Mercado (por exemplo `Balcão`). |
| `ENTRY_DATE` | `date` | Data de referência. |
| `ENTRY_TIME` | `str` | Hora de entrada, em texto ISO da B3. |
| `ENTRY_SELLER` | `str` | Código do participante doador. |
| `ENTRY_SELLER_NM` | `str` | Nome do doador. |
| `ENTRY_BUYER` | `str` | Código do participante tomador. |
| `ENTRY_BUYER_NM` | `str` | Nome do tomador. |
| `UPDATE_ACTION` | `str` | Ação de atualização (por exemplo `Novo (0)`). |
| `TRADE_SESSION_ID` | `str` | Tipo de sessão do pregão: regular ou não. |
| `SELLER` | `str` | Cabeçalho do grupo "Participante doador" da tabela da B3: sempre nulo. |
| `BUYER` | `str` | Cabeçalho do grupo "Participante tomador" da tabela da B3: sempre nulo. |

`SELLER` e `BUYER` não carregam dados: são cabeçalhos de grupos de colunas. Ficam no `DataFrame`
porque a fonte os envia, tipados como texto. As linhas trazem ainda uma posição final sem nome,
sempre nula, que o _reader_ descarta.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiBtbLoanTradesReader

df = BdiBtbLoanTradesReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "QUANTITY", "RATE", "TRADE_ID"]].head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Quantidade emprestada por instrumento

```python
print(df.groupby("TCKR_SYMB")["QUANTITY"].sum().sort_values(ascending=False).head(10))
```

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiBtbLoanTradesReader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
