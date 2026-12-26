---
nav: Opções de compra mais negociadas
nav_order: 32
readme_order: 2
readme: |
  [`BdiDerivativesCallsMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_calls_most_traded/) — as opções de compra de maior volume no pregão (`OptionsPurshase`).
---

# **Opções de compra mais negociadas — BDI**

Leitura do ranking das **opções de compra** de maior volume no pregão (tabela `OptionsPurshase` da
B3, grafia da própria B3), publicado no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesCallsMostTradedReader` baixa a tabela do pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma
linha por série de opção: vencimento, preço de exercício, volume negociado e participação.

O ranking é curto (cinco linhas em 09/12/2026) e cabe em **uma página**. Pedir a página 2 não
encerra a leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ lê só a primeira.

É um **contrato de coluna completa**: as 5 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. A B3 não publica glossário para esta tabela: o
**layout foi inferido do _payload_ ao vivo** (09/12/2026), cujos rótulos de coluna
(`friendlyNamePt`) descrevem cada campo. Cada linha traz ainda um sexto valor sem coluna, sempre
nulo, que o _reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Código da opção ("Opções"). |
| `DUE_DATE` | `date` | Vencimento. A fonte envia um _timestamp_ (`T20:59:59`); fica só a data. |
| `EXER_PRIC` | `Decimal` | Preço de exercício, em R$. |
| `VLM_TRADED_DAY` | `Decimal` | Volume negociado, em R$ mil. |
| `PART` | `Decimal` | Participação, em %, com a precisão que a fonte envia. |

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesCallsMostTradedReader

df = BdiDerivativesCallsMostTradedReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "DUE_DATE", "EXER_PRIC", "VLM_TRADED_DAY"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesCallsMostTradedReader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
