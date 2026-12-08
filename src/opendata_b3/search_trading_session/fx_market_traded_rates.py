"""B3 FX market — traded rates, opening parameters and contracted transactions (``CT{yymmdd}``).

One record per settlement day, fixed-width (139 characters), laid out as in B3's ``Ctaammdd.xls``
document. Rates carry 4 implied decimals, ``SCENARIO_CODE`` 2 and the contracted USD/BRL amounts
2, all as exact :class:`~decimal.Decimal`. The download is a ZIP holding a ZIP holding the text
member; nothing is executed.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.fx_market_traded_rates import (
    FX_MARKET_TRADED_RATES,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class FxMarketTradedRatesReader(_BasePregaoFixedWidthReader):
    """Reader for the FX market traded rates file of a trading session."""

    str_source_key = "fx_market_traded_rates"
    cls_contract = FX_MARKET_TRADED_RATES
    # (column, start, end), 1-based inclusive, straight from the layout document.
    tuple_fields = (
        ("TRANSACTION_ID", 1, 8),
        ("FILE_DATE", 9, 16),
        ("RATES_TRADE_DATE", 17, 24),
        ("RATES_SETTLEMENT_DATE", 25, 32),
        ("RATE_MAX", 33, 41),
        ("RATE_MIN", 42, 50),
        ("RATE_AVG", 51, 59),
        ("OPENING_TRADE_DATE", 60, 67),
        ("OPENING_SETTLEMENT_DATE", 68, 75),
        ("OPENING_RATE", 76, 84),
        ("SCENARIO_CODE", 85, 89),
        ("CONTRACTED_TRADE_DATE", 90, 97),
        ("CONTRACTED_SETTLEMENT_DATE", 98, 105),
        ("CONTRACTED_COUNT", 106, 113),
        ("CONTRACTED_USD", 114, 126),
        ("CONTRACTED_BRL", 127, 139),
    )
    dict_implied_decimals = {
        "RATE_MAX": 4,
        "RATE_MIN": 4,
        "RATE_AVG": 4,
        "OPENING_RATE": 4,
        "SCENARIO_CODE": 2,
        "CONTRACTED_USD": 2,
        "CONTRACTED_BRL": 2,
    }
    dict_dtypes = {"TRANSACTION_ID": "string", "CONTRACTED_COUNT": "Int64"}
    list_date_cols = (
        "FILE_DATE",
        "RATES_TRADE_DATE",
        "RATES_SETTLEMENT_DATE",
        "OPENING_TRADE_DATE",
        "OPENING_SETTLEMENT_DATE",
        "CONTRACTED_TRADE_DATE",
        "CONTRACTED_SETTLEMENT_DATE",
    )
    list_decimal_cols = tuple(dict_implied_decimals)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=CT{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=CT{self.date_ref:%y%m%d}.zip"
