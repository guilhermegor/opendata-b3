---
nav: Estatísticas de safra, café Conilon
nav_order: 15
readme_order: 24
readme: |
  [`BdiDerivativesCropStatisticsCoffeeConilonReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_crop_statistics_coffee_conilon/) — as estatísticas de safra dos lotes de café Conilon certificados e aprovados (`CNLHarvestCoffeApprov`).
---

# **Estatísticas de safra, café Conilon aprovado — BDI**

Leitura das estatísticas de safra dos **lotes de café Conilon certificados e aprovados** (tabela
`CNLHarvestCoffeApprov` da B3), publicadas no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesCropStatisticsCoffeeConilonReader` baixa a tabela do pregão, valida o **contrato**
de colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um
`DataFrame` com uma linha por safra.

A tabela é minúscula (uma safra em 09/12/2026) e cabe em **uma página**; a página 2 vem vazia.
O _reader_ declara `int_max_pages = 1` explicitamente.

É um **contrato de coluna completa**: as 8 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. A B3 não publica glossário para esta tabela: o
**layout foi inferido do _payload_ ao vivo** (09/12/2026). Os rótulos do _payload_
(`friendlyNamePt`) estão deslocados em relação aos nomes dos campos; as colunas seguem os nomes dos
campos, como a fonte os envia. Cada linha traz ainda um nono valor sem coluna, sempre nulo, que o
_reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Safra ("Safra"), por exemplo `2026/2027`. O nome da coluna é o da B3. |
| `TOTA` | `Int64` | Quantidade total ("Total"). |
| `AGIO` | `Int64` | Rotulada "Ágio++": lotes negociados a preço significativamente maior que o nominal. |
| `BASE` | `Int64` | Rotulada "Agio+": lotes negociados a preço maior que o nominal. |
| `DES_AGIO` | `Int64` | Rotulada "Base": lotes na base, **não** deságio. A dica da B3 fala em "quantidade de café que compõe um lote padrão", mas o valor é uma contagem que entra em `TOTAL`. |
| `NON_STANDARD` | `Int64` | Fora de padrão. |
| `TOTAL` | `Int64` | "Total" (coluna distinta de `TOTA`). |
| `PERCE` | `Decimal` | Participação, em %, com a precisão que a fonte envia. |

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesCropStatisticsCoffeeConilonReader

df = BdiDerivativesCropStatisticsCoffeeConilonReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "TOTA", "PERCE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesCropStatisticsCoffeeConilonReader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
