"""Theoretical portfolio of the IBrX 50 (``index=IBXL``).

Reads B3's ``indexProxy/indexCall/GetPortfolioDay`` for the current day's theoretical portfolio:
one row per asset with its weight (``PART``, exact ``Decimal``), theoretical quantity and the
index totals. Paging, the declared-total check and typing live in
:class:`~opendata_b3.market_data._base_theoretical_portfolio_reader._BaseTheoreticalPortfolioReader`.

Usage::

    from opendata_b3.market_data import Ibrx50TheoreticalPortfolioReader

    df = Ibrx50TheoreticalPortfolioReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.market_data.theoretical_portfolio_ibxl import (
    THEORETICAL_PORTFOLIO_IBXL,
)
from opendata_b3.market_data._base_theoretical_portfolio_reader import (
    _BaseTheoreticalPortfolioReader,
)


class Ibrx50TheoreticalPortfolioReader(_BaseTheoreticalPortfolioReader):
    """Reader for the IBrX 50 theoretical portfolio.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_index_code : str
        B3's index code, ``IBXL``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    """

    str_source_key = "theoretical_portfolio_ibxl"
    str_index_code = "IBXL"
    cls_contract = THEORETICAL_PORTFOLIO_IBXL
