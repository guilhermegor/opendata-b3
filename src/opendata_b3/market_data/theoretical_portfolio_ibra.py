"""Theoretical portfolio of the IBrA (Índice Brasil Amplo) (``index=IBRA``).

Reads B3's ``indexProxy/indexCall/GetPortfolioDay`` for the current day's theoretical portfolio:
one row per asset with its weight (``PART``, exact ``Decimal``), theoretical quantity and the
index totals. Paging, the declared-total check and typing live in
:class:`~opendata_b3.market_data._base_theoretical_portfolio_reader._BaseTheoreticalPortfolioReader`.

Usage::

    from opendata_b3.market_data import IbraTheoreticalPortfolioReader

    df = IbraTheoreticalPortfolioReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.market_data.theoretical_portfolio_ibra import (
    THEORETICAL_PORTFOLIO_IBRA,
)
from opendata_b3.market_data._base_theoretical_portfolio_reader import (
    _BaseTheoreticalPortfolioReader,
)


class IbraTheoreticalPortfolioReader(_BaseTheoreticalPortfolioReader):
    """Reader for the IBrA (Índice Brasil Amplo) theoretical portfolio.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_index_code : str
        B3's index code, ``IBRA``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    """

    str_source_key = "theoretical_portfolio_ibra"
    str_index_code = "IBRA"
    cls_contract = THEORETICAL_PORTFOLIO_IBRA
