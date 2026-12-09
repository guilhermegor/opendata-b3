# **Dados de mercado**

A seção `opendata_b3.market_data` lê conjuntos de dados servidos pelos _proxies_ do sistema de
listados da B3 (`sistemaswebb3-listados.b3.com.br`). Hoje ela traz as **carteiras teóricas** dos
índices Ibovespa, IBrA e IBrX 50.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Carteira teórica do Ibovespa](theoretical_portfolio_ibov.md)** —
  `IbovTheoreticalPortfolioReader` (`index=IBOV`).
- **[Carteira teórica do IBrA](theoretical_portfolio_ibra.md)** —
  `IbraTheoreticalPortfolioReader` (`index=IBRA`).
- **[Carteira teórica do IBrX 50](theoretical_portfolio_ibxl.md)** —
  `Ibrx50TheoreticalPortfolioReader` (`index=IBXL`, o código que a B3 usa para o IBrX 50).

Os três compartilham a mesma base e a mesma forma de resposta; só o código do índice muda.

## Paginação pelo total declarado

A resposta traz `page.totalRecords` e `page.totalPages`. O _reader_ lê página a página **até
`totalPages`** e falha com `ValueError` se a soma das linhas não for igual a `totalRecords` (ou se
uma página vier vazia antes do fim). A semente `stpstone` pedia só a página 1 (`pageSize=120`) e,
para o IBrA (148 ativos em duas páginas), perdia 28 ativos, 21,224% do peso do índice.

O endpoint só serve a carteira **do dia corrente** e não tem parâmetro de data; por isso os
_readers_ não recebem `date_ref`. A data da carteira vem na coluna `INFERIDO_DATA`.
