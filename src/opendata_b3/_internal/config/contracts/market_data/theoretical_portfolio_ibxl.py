"""Data contract — IBrX 50 theoretical portfolio (``indexProxy/indexCall/GetPortfolioDay``).

Same shape as the Ibovespa contract (see ``theoretical_portfolio_ibov``); only the index differs.
B3's code for the IBrX 50 is ``IBXL`` (the stpstone seed names the dataset ``ibrx50`` but sends
``IBXL``).
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


THEORETICAL_PORTFOLIO_IBXL = FileContract(
    "IBrX 50 Theoretical Portfolio",
    "theoretical_portfolio_ibxl",
    (
        "DATE",
        "INFERIDO_INDICE",
        "COD",
        "ASSET",
        "TYPE",
        "PART",
        "THEORICAL_QTY",
        "HEADER_THEORICAL_QTY",
        "REDUCTOR",
    ),
    (),
)
