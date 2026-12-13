"""Data contract — IBrA theoretical portfolio (``indexProxy/indexCall/GetPortfolioDay``).

Same shape as the Ibovespa contract (see ``theoretical_portfolio_ibov``); only the index differs.
The live ``IBRA`` portfolio holds 148 assets over two pages of 120 — the case the stpstone seed
lost 28 rows on.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


THEORETICAL_PORTFOLIO_IBRA = FileContract(
    "IBrA Theoretical Portfolio",
    "theoretical_portfolio_ibra",
    (
        "INFERIDO_DATA",
        "INFERIDO_INDICE",
        "CODIGO",
        "ACAO",
        "TIPO",
        "PART",
        "QTDE_TEORICA",
        "QUANTIDADE_TEORICA_TOTAL",
        "REDUTOR",
    ),
    (),
)
