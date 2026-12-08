"""B3 derivatives market — swap market rates (``TS{yymmdd}.ex_``).

One record per curve vertex, fixed-width (72 characters), laid out as in B3's ``TaxaSwap.xls``
document. ``THEORETICAL_RATE`` is the document's signed field with 7 implied decimals, as an
exact :class:`~decimal.Decimal`; ``VERTEX_CODE`` keeps its zero padding as text.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_swap_market_rates import (  # noqa: E501
    DERIVATIVES_MARKET_SWAP_MARKET_RATES,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class DerivativesMarketSwapMarketRatesReader(_BasePregaoFixedWidthReader):
    """Reader for the swap market rates file of a trading session."""

    str_source_key = "derivatives_market_swap_market_rates"
    cls_contract = DERIVATIVES_MARKET_SWAP_MARKET_RATES
    # (column, start, end), 1-based inclusive, straight from the layout document.
    tuple_fields = (
        ("TRANSACTION_ID", 1, 6),
        ("TRANSACTION_COMPLEMENT", 7, 9),
        ("RECORD_TYPE", 10, 11),
        ("FILE_DATE", 12, 19),
        ("FORWARD_CURVE_CODE", 20, 21),
        ("RATE_CODE", 22, 26),
        ("RATE_DESCRIPTION", 27, 41),
        ("CALENDAR_DAYS", 42, 46),
        ("DRAW_COUNT", 47, 51),
        ("RATE_SIGN", 52, 52),
        ("THEORETICAL_RATE", 53, 66),
        ("VERTEX_TYPE", 67, 67),
        ("VERTEX_CODE", 68, 72),
    )
    dict_implied_decimals = {"THEORETICAL_RATE": 7}
    dict_signs = {"THEORETICAL_RATE": "RATE_SIGN"}
    dict_dtypes = {
        "TRANSACTION_ID": "string",
        "TRANSACTION_COMPLEMENT": "string",
        "RECORD_TYPE": "string",
        "FORWARD_CURVE_CODE": "string",
        "RATE_CODE": "string",
        "RATE_DESCRIPTION": "string",
        "CALENDAR_DAYS": "Int64",
        "DRAW_COUNT": "Int64",
        "VERTEX_TYPE": "string",
        "VERTEX_CODE": "string",
    }
    list_date_cols = ("FILE_DATE",)
    list_decimal_cols = ("THEORETICAL_RATE",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=TS{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=TS{self.date_ref:%y%m%d}.ex_"
