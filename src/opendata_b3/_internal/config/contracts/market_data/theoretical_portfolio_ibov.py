"""Data contract — Ibovespa theoretical portfolio (``indexProxy/indexCall/GetPortfolioDay``).

B3 publishes no layout document for this endpoint: the contract is the JSON the listed-systems
proxy itself returns (``results[]`` rows plus the ``header`` totals), captured live on
2026-12-08 for ``IBOV`` (76 assets), ``IBRA`` (148) and ``IBXL`` (50). The three indices share
one shape, so the three theoretical-portfolio contracts list the same columns.

Names are the JSON keys in ``UPPER_SNAKE`` (``cod`` -> ``COD``, ``theoricalQty`` ->
``THEORICAL_QTY``, B3's spelling). The ``header`` values ``date``, ``reductor`` and
``theoricalQty`` travel on every row; ``theoricalQty`` exists in the header and in the rows, so
the header one is ``HEADER_THEORICAL_QTY``. ``INFERIDO_INDICE``, the index code sent in the
request, is in no response, so it keeps the ``INFERIDO_`` prefix.

This is a **subset** contract (``bool_full_column=False``): it requires the columns every row
carries. ``SEGMENT`` and ``PART_ACUM`` are always null in the live source today, so they are
typed but not required.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


THEORETICAL_PORTFOLIO_IBOV = FileContract(
    "Ibovespa Theoretical Portfolio",
    "theoretical_portfolio_ibov",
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
