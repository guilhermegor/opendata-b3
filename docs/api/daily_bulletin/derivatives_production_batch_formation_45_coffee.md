---
nav: Locais de formação de lotes, café 4/5
nav_order: 14
readme_order: 23
readme: |
  [`BdiDerivativesProductionBatchFormation45CoffeeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_production_batch_formation_45_coffee/) — os locais de formação dos lotes de café tipo 4/5 (`DistrionCoffeLocation`).
---

# **Locais de formação de lotes, café tipo 4/5 — BDI**

Leitura dos **locais de formação dos lotes de café tipo 4/5** (tabela `DistrionCoffeLocation` da
B3, grafia da própria B3), publicados no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesProductionBatchFormation45CoffeeReader` baixa a tabela do pregão, valida o
**contrato** de colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e devolve
um `DataFrame` com uma linha por local de formação.

A tabela é pequena (17 locais em 09/12/2026) e cabe em **uma página**. Pedir a página 2 não
encerra a leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ declara
`int_max_pages = 1` explicitamente.

É um **contrato de coluna completa**: as 8 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. A B3 não publica glossário para esta tabela: o
**layout foi inferido do _payload_ ao vivo** (09/12/2026), cujos rótulos (`friendlyNamePt`) e dicas
(`tooltipPt`) descrevem cada campo e **coincidem** com os nomes dos campos. Cada linha traz ainda um
nono valor sem coluna, sempre nulo, que o _reader_ descarta.

| Coluna | Rótulo da B3 | Tipo | Observação |
|--------|--------------|------|-----------|
| `TCKR_SYMB` | "Local" | `str` | Estado, cidade, código e operador do armazém, por exemplo `MG - GUAXUPE - 30028 - COOP. REG. DE C`. O nome da coluna é o da B3. |
| `AGIO` | "Ágio" | `Int64` | Lotes negociados a preço maior que o nominal. |
| `BASE` | "Base" | `Int64` | Lotes na base, sem ágio nem deságio. A dica da B3 fala em "quantidade de café que compõe um lote padrão", mas o valor varia por local e, nos pregões medidos (09/12/2026 e 22/12/2026), soma com os demais em `TOTAL`. |
| `DES_AGIO` | "Deságio" | `Int64` | Lotes negociados a preço menor que o nominal. |
| `NON_STANDARD` | "Fora do padrão" | `Int64` | Coluna oculta na tela da B3, mas enviada no _payload_. |
| `TOTAL` | "Total" | `Int64` | Total do local. |
| `PERCE` | "Participação (%)" | `Decimal` | Participação do local no total de lotes da tabela: `TOTAL` sobre a soma de `TOTAL` do pregão, arredondado (conferido em 19 pregões; a dica da B3 diz "percentual em relação ao lote"). Com o texto exato da fonte (a B3 imprime ruído de ponto flutuante, como `14.000000000000002`). |
| `BATCH_QUANT` | "Quantidade por lote" | `Int64` | Grupo de cabeçalho; **nulo em todas as linhas** da amostra, mantido por ser coluna da fonte. O tipo inteiro é uma suposição. |

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesProductionBatchFormation45CoffeeReader

df = BdiDerivativesProductionBatchFormation45CoffeeReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "BASE", "TOTAL", "PERCE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesProductionBatchFormation45CoffeeReader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
