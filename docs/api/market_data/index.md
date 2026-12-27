# **Dados de mercado**

A seção `opendata_b3.market_data` lê conjuntos de dados servidos pelos _proxies_ do sistema de
listados da B3 (`sistemaswebb3-listados.b3.com.br`). Hoje ela traz as **carteiras teóricas** dos
índices Ibovespa, IBrA e IBrX 50, o **cadastro de companhias listadas** (empresas, classificação setorial e proventos em dinheiro) e o **detalhe de um título pelo ISIN**.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Carteira teórica do Ibovespa](theoretical_portfolio_ibov.md)** —
  `IbovTheoreticalPortfolioReader` (`index=IBOV`).
- **[Carteira teórica do IBrA](theoretical_portfolio_ibra.md)** —
  `IbraTheoreticalPortfolioReader` (`index=IBRA`).
- **[Carteira teórica do IBrX 50](theoretical_portfolio_ibxl.md)** —
  `Ibrx50TheoreticalPortfolioReader` (`index=IBXL`, o código que a B3 usa para o IBrX 50).

- **[Empresas listadas](b3_listed_companies.md)** — `B3ListedCompaniesReader`.
- **[Classificação setorial](b3_industry_classification.md)** — `B3IndustryClassificationReader`.
- **[Proventos em dinheiro](b3_listed_cash_dividends.md)** — `B3ListedCashDividendsReader`.
- **[Detalhe de ISIN](b3_isin_detail.md)** — `B3IsinDetailReader`.
- **[Resumo mensal de negociação](b3_monthly_trading_summary.md)** — `B3MonthlyTradingSummaryReader`
  (página do portal legado `bvmf.bmfbovespa.com.br`).

As três carteiras compartilham a mesma base e a mesma forma de resposta; só o código do índice muda.

## Paginação pelo total declarado

A resposta traz `page.totalRecords` e `page.totalPages`. O _reader_ lê página a página **até
`totalPages`** e falha com `ValueError` se a soma das linhas não for igual a `totalRecords` (ou se
uma página vier vazia antes do fim). A semente `stpstone` pedia só a página 1 (`pageSize=120`) e,
para o IBrA (148 ativos em duas páginas), perdia 28 ativos, 21,224% do peso do índice.

O endpoint só serve a carteira **do dia corrente** e não tem parâmetro de data; por isso os
_readers_ não recebem `date_ref`. A data da carteira vem na coluna `INFERIDO_DATA`.

## Companhias listadas (`listedCompaniesProxy`)

Os três _readers_ de companhias leem `listedCompaniesProxy/CompanyCall`. Empresas e proventos
paginam: começam na página 1 (a página 0 repete a 1), terminam em `totalPages` e falham com
`ValueError` se a B3 recusar o `pageSize`. A classificação setorial é uma única chamada, sem
paginação. O idioma é fixo em `pt-br` e a verificação TLS fica ligada. O cadastro da CVM
(`cad_cia_aberta`) vive no `opendata-cvm`: una por `CODE_CVM` ↔ `CD_CVM`.

## Artefato bruto — `path_raw`

Só o resumo mensal recebe um mês, que entra no nome; os outros _readers_ não têm data. Os nomes
dos arquivos:

| _Reader_ | Nome |
|----------|------|
| Carteiras teóricas | `<source_key>_page_0001.json` |
| Empresas listadas | `b3_listed_companies_page_0001.json` |
| Proventos em dinheiro | `b3_listed_cash_dividends_<nome de pregão>_page_0001.json` |
| Classificação setorial | `industry_classification.json` |
| Detalhe de ISIN | `b3_isin_detail_<ISIN>.json` |
| Resumo mensal de negociação | `b3_monthly_trading_summary_<código>_<AAAAMM>.html` |

No nome de pregão, espaço, barra e outros caracteres especiais são codificados: `KLABIN S/A` vira
`KLABIN%20S%2FA`.

_Readers_ e empresas diferentes podem usar o mesmo diretório. Uma nova leitura substitui os
arquivos de mesmo nome: para guardar o histórico, use um diretório por coleta. Se ela tiver menos
páginas, as páginas antigas que sobram ficam no diretório.
