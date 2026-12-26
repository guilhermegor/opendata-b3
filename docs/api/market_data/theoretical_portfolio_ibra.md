---
nav: Carteira teórica do IBrA
nav_order: 2
---

# **Carteira teórica do IBrA**

Leitura da carteira teórica vigente do **IBrA** (Índice Brasil Amplo, `index=IBRA`), do endpoint
`indexProxy/indexCall/GetPortfolioDay` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Carteira do Ibovespa](theoretical_portfolio_ibov.md)

---

## Descrição

`IbraTheoreticalPortfolioReader` devolve **uma linha por ativo**: 148 em 08/12/2026, em **duas
páginas** de até 120. O _reader_ pagina até `totalPages` e confere que o número de linhas é igual a
`totalRecords`; a semente `stpstone` lia só a página 1 e perdia 28 ativos (21,224% do peso).

As colunas, os tipos e as regras são os mesmos da [carteira do Ibovespa](theoretical_portfolio_ibov.md).

---

## Exemplos

```python
from opendata_b3.market_data import IbraTheoreticalPortfolioReader

df = IbraTheoreticalPortfolioReader().read()
assert len(df) == 148  # o total declarado pela B3 em 08/12/2026
print(df["PART"].sum())  # Decimal("100.000")
```
