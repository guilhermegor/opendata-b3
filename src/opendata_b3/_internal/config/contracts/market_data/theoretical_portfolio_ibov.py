"""Data contract — Ibovespa theoretical portfolio (``indexProxy/indexCall/GetPortfolioDay``).

B3 publishes no layout document for this endpoint: the contract is the JSON the listed-systems
proxy itself returns (``results[]`` rows plus the ``header`` totals), captured live on
2026-12-08 for ``IBOV`` (76 assets), ``IBRA`` (148) and ``IBXL`` (50). The three indices share
one shape, so the three theoretical-portfolio contracts list the same columns.

Names follow the library convention (``TCKR_SYMB`` for the ticker, ``RPT_DT`` for the session
date). ``header`` totals travel on every row (``TTL_THRTCL_QTY``, ``RDCTR``).

This is a **subset** contract (``bool_full_column=False``): it requires the columns every row
carries. ``SGMT`` and ``PART_ACCUM_PCT`` are always null in the live source today, so they are
typed but not required.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


THEORETICAL_PORTFOLIO_IBOV = FileContract(
    "Ibovespa Theoretical Portfolio",
    "theoretical_portfolio_ibov",
    (
        "RPT_DT",
        "INDX_CD",
        "TCKR_SYMB",
        "ASST_NM",
        "SHR_TP",
        "PART_PCT",
        "THRTCL_QTY",
        "TTL_THRTCL_QTY",
        "RDCTR",
    ),
    (),
)
