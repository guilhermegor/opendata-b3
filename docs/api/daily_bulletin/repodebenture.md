---
nav: Negociações compromissadas de debêntures
nav_order: 29
readme_order: 26
readme: |
  [`BdiRepodebentureReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/repodebenture/) — as negociações compromissadas com debêntures (`Repodebenture`).
---

# **Negociações compromissadas de debêntures — BDI**

Leitura das operações compromissadas com **debêntures** (tabela `Repodebenture` da B3), publicada no
Boletim Diário do Pregão, na classificação _Renda fixa_.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiRepodebentureReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma linha por
instrumento e data de compromisso: número de negócios, quantidade negociada, prazo em dias e valor
financeiro. São as negociações compromissadas de compra e venda com compromisso de revenda ou
recompra em data futura, registradas na plataforma NoMe, com tipos de operação prefixada ou
pós-fixada e apenas as negociações finalizadas.

O endpoint é **paginado de verdade**: uma sessão ocupa várias páginas de 1 000 linhas (quatro em
04/12/2026, com 3 505 linhas) e o _reader_ lê até a primeira página vazia. A API não informa o
total. Para que uma linha não se repita nem se perca na fronteira entre páginas, o _reader_ pede
uma ordem (`?sort=`) por todas as colunas, exceto a data de referência: as linhas são todas
distintas, então não há empate. Em 01, 03 e 04/12/2026 a leitura ordenada devolveu exatamente as
mesmas linhas da leitura padrão, sem repetição.

É um **contrato de coluna completa**: as 7 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. Os nomes foram confirmados contra uma resposta **ao
vivo** e o glossário _Debêntures negociações compromissadas (Balcão)_ (15/12/2025). O glossário e a
API concordam em quantidade e ordem das colunas.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data de referência: o dia em que os negócios ocorreram. |
| `TCKR_SYMB` | `str` | Código do instrumento financeiro (_Código IF_ no glossário). |
| `NUMBER_OF_DEALINGS` | `Int64` | Quantidade de negócios realizados no dia. |
| `QUANTITY_TRADED` | `Int64` | Quantidade negociada. |
| `COMMITMENT_DATE` | `date` | Data em que o compromisso deve ser liquidado ou honrado. |
| `TERM` | `Int64` | Prazo: dias entre as datas de registro e de compromisso. |
| `FINANCIAL_VALUE` | `Decimal` | Valor financeiro total das negociações, em R$. |

Nenhuma coluna é nula em nenhuma linha nas três sessões conferidas. O mesmo instrumento pode ter
mais de uma linha para a mesma data de compromisso (em 04/12/2026, `BATA11`).

O glossário rotula todos os campos não-data como "alfanumérico" e descreve `QUANTITY_TRADED` como
"valor médio das operações". A API os envia como números e a descrição em inglês é _Quantity
traded_; o _reader_ segue a API: inteiros para contagens e prazo, `Decimal` para o valor.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiRepodebentureReader

df = BdiRepodebentureReader(date(2026, 12, 4)).read()
print(df[["TCKR_SYMB", "COMMITMENT_DATE", "TERM", "FINANCIAL_VALUE"]].head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 só serve uma janela
curta de datas; os dados anteriores a 11/12/2025 estão em _Dados por Ativos_ no site.

### Maiores valores financeiros

`FINANCIAL_VALUE` é um `Decimal` exato, seguro para ordenar e somar:

```python
top = df.sort_values("FINANCIAL_VALUE", ascending=False).head(10)
print(top[["TCKR_SYMB", "TERM", "FINANCIAL_VALUE"]])
```

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiRepodebentureReader(
    date(2026, 12, 4), path_raw=Path("/data/bronze/b3")
).read()
```
