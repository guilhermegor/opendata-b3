---
nav: Estatísticas de safra, café Arábica 4/5
nav_order: 12
readme_order: 14
readme: |
  [`BdiDerivativesCropStatisticsCoffee45Reader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_crop_statistics_coffee_45/) — as estatísticas de safra dos lotes de café Arábica 4/5 certificados e aprovados (`HarvestCoffeApprov`).
---

# **Estatísticas de safra, café Arábica 4/5 aprovado — BDI**

Leitura das estatísticas de safra dos **lotes de café certificados e aprovados** (café Arábica 4/5;
tabela `HarvestCoffeApprov` da B3, grafia da própria B3), publicadas no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesCropStatisticsCoffee45Reader` baixa a tabela do pregão, valida o **contrato** de
colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame`
com uma linha por safra.

A tabela é minúscula (duas safras em 09/12/2026) e cabe em **uma página**. Pedir a página 2 não
encerra a leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ lê só a primeira.

É um **contrato de coluna completa**: as 8 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. A B3 não publica glossário para esta tabela: o
**layout foi inferido do _payload_ ao vivo** (09/12/2026), cujos rótulos (`friendlyNamePt`) e dicas
(`tooltipPt`) descrevem cada campo. Cada linha traz ainda um nono valor sem coluna, sempre nulo, que
o _reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Safra ("Safra"), por exemplo `2025/2026`. O nome da coluna é o da B3. |
| `TOTA` | `Int64` | Quantidade total do lote ("Total"). |
| `AGIO` | `Int64` | Ágio: lotes negociados a preço maior que o nominal. |
| `BASE` | `Int64` | Lotes na base, sem ágio nem deságio (ver a nota abaixo). |
| `DES_AGIO` | `Int64` | Deságio: lotes negociados a preço menor que o nominal. |
| `NON_STANDARD` | `Int64` | Fora de padrão. |
| `TOTAL` | `Int64` | Total classificado da safra; inclui `BASE` (ver a nota abaixo). Coluna distinta de `TOTA`. |
| `PERCE` | `Decimal` | Participação de `TOTAL` em `TOTA`, em %, com a precisão que a fonte envia. |

**As dicas da B3 não batem com os dados.** A B3 descreve `BASE` como "quantidade de café que compõe
um lote padrão" e `TOTAL` como "total de ágio e deságio". Nas quatro linhas medidas (pregões de
09/12/2026 e 22/12/2026), `BASE` varia por safra e `AGIO + BASE + DES_AGIO` é igual a `TOTAL`. A
descrição acima segue os dados.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesCropStatisticsCoffee45Reader

df = BdiDerivativesCropStatisticsCoffee45Reader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "TOTA", "PERCE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesCropStatisticsCoffee45Reader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
