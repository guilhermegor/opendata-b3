# #88, #89, #90 — carteiras teóricas do IBOV, IBRA e IBXL

Branch: `feat/88-theoretical-portfolios`.

## Checklist

- [x] Seção `market_data` criada (decisão do dono: carteiras teóricas vão para `market_data`)
- [x] Base `_BaseTheoreticalPortfolioReader` parametrizada por código do índice
- [x] Paginação pelo total declarado (`totalPages`) e conferência de `totalRecords`
- [x] Contratos `THEORETICAL_PORTFOLIO_IBOV/IBRA/IBXL`, tipos explícitos (`Decimal`, `Int64`)
- [x] Testes unitários (IBRA com 148 linhas em duas páginas; total divergente; tipos)
- [x] Páginas de documentação, `index.md` da API e `mkdocs.yml`

## Decisões

- Fonte: endpoint JSON `indexProxy/indexCall/GetPortfolioDay`; a B3 não publica glossário, então o
  contrato é o JSON medido ao vivo em 08/12/2026.
- O IBrX 50 usa o código `IBXL` (a semente `stpstone` já enviava `IBXL`).
- Bug da semente corrigido: página fixa 1 perdia 28 dos 148 ativos do IBRA.
- `listedCompaniesProxy` não é usado por estes leitores; o bug da página 0 duplicando a página 1
  fica para o leitor que o usar (#248).
- Sem `date_ref`: o endpoint só serve o dia corrente.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
