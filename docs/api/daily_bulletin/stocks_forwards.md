---
nav: Mercado a termo de ações
nav_order: 25
readme_order: 21
readme: |
  [`BdiStocksForwardsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_forwards/) — as operações do mercado a termo de ações, por ativo e prazo (`ForwardMarket`).
---

# **Mercado a termo de ações — BDI**

Leitura da tabela `ForwardMarket` da B3, publicada no Boletim Diário do Pregão: as operações do mercado a termo de ações, por ativo e prazo.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiStocksForwardsReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. A B3 não publica documento de layout para esta tabela: o
**layout foi inferido do _payload_ ao vivo**.

Uma linha por **ativo e prazo**: (`TCKR_SYMB`, `TERM`) é único em cada um dos 19 pregões medidos
(27/11/2026 a 23/12/2026), e `TCKR_SYMB` sozinho se repete (até 12 vezes). De 69 a 192 linhas.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Código a termo (termina em `T`). |
| `COMPANY` | `str` | "Empresa/Ação". |
| `COD` | `str` | A B3 rotula "Código IF", mas traz a **especificação do papel** (`ON      NM`). |
| `TERM` | `Int64` | "Prazo" (de 16 a 565 na amostra). |
| `OPENING` | `Decimal` | "Preço de abertura". |
| `MINIMUM` | `Decimal` | "Preço mínimo". |
| `MAXIMUM` | `Decimal` | "Preço máximo". |
| `AVERAGE` | `Decimal` | "Preço médio". |
| `CLOSING` | `Decimal` | "Preço fechamento". |
| `OSCILLATION` | `Decimal` | "Oscilação (%)". Sempre nula. |
| `PCH_PRIC` | `Decimal` | "Compra (R$)". Sempre nula. |
| `SL_PRIC` | `Decimal` | "Venda (R$)". Sempre nula. |
| `NUM` | `Int64` | "Número". |
| `TRAD_QTY` | `Int64` | "Quantidade". |
| `OFFERS` | `Decimal` | "Ofertas". Sempre nula. |
| `TRADES` | `Decimal` | "Negócios realizados". Sempre nula. |

`OSCILLATION`, `PCH_PRIC`, `SL_PRIC`, `OFFERS` e `TRADES` vieram nulas nas 2.591 linhas medidas.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiStocksForwardsReader

df = BdiStocksForwardsReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "TERM", "CLOSING"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiStocksForwardsReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
