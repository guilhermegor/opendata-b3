---
nav: Carteira teórica do IBrX 50
nav_order: 3
---

# **Carteira teórica do IBrX 50**

Leitura da carteira teórica vigente do **IBrX 50** (`index=IBXL`), do endpoint
`indexProxy/indexCall/GetPortfolioDay` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Carteira do Ibovespa](theoretical_portfolio_ibov.md)

---

## Descrição

`Ibrx50TheoreticalPortfolioReader` devolve **uma linha por ativo** (50 em 08/12/2026). O código que
a B3 usa para o IBrX 50 é `IBXL`; a semente `stpstone` chama o conjunto de `ibrx50`, mas envia
`IBXL`. As colunas, os tipos e as regras são os mesmos da
[carteira do Ibovespa](theoretical_portfolio_ibov.md).

---

## Exemplos

```python
from opendata_b3.market_data import Ibrx50TheoreticalPortfolioReader

df = Ibrx50TheoreticalPortfolioReader().read()
print(df[["CODIGO", "PART"]].head())
```
