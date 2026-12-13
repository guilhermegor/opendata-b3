"""Theoretical portfolio of the Ibovespa (``index=IBOV``).

Reads B3's ``indexProxy/indexCall/GetPortfolioDay`` for the current day's theoretical portfolio:
one row per asset with its weight (``PART``, exact ``Decimal``), theoretical quantity and the
index totals. Paging, the declared-total check and typing live in
:class:`~opendata_b3.market_data._base_theoretical_portfolio_reader._BaseTheoreticalPortfolioReader`.

Usage::

    from opendata_b3.market_data import IbovTheoreticalPortfolioReader

    df = IbovTheoreticalPortfolioReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.market_data.theoretical_portfolio_ibov import (
    THEORETICAL_PORTFOLIO_IBOV,
)
from opendata_b3.market_data._base_theoretical_portfolio_reader import (
    _BaseTheoreticalPortfolioReader,
)


class IbovTheoreticalPortfolioReader(_BaseTheoreticalPortfolioReader):
    """Reader for the Ibovespa theoretical portfolio.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_index_code : str
        B3's index code, ``IBOV``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    """

    str_source_key = "theoretical_portfolio_ibov"
    str_index_code = "IBOV"
    cls_contract = THEORETICAL_PORTFOLIO_IBOV
