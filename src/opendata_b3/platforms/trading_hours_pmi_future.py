"""Trading hours of the price-index (inflation) derivatives, by contract.

Reads the first table of B3's *Indices* page (Trading hours > Derivatives): the DAP, DAF and DAI
contracts with the regular hours, the order cancellation windows, the electronic call, the
extended hours (T+0) and the after-hours (T+1).

Usage::

    from opendata_b3.platforms import TradingHoursPmiFutureReader

    df = TradingHoursPmiFutureReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import TRADING_HOURS_PMI_FUTURE
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms._derivatives_columns import DERIVATIVES_COLUMNS


class TradingHoursPmiFutureReader(_BaseTradingHoursReader):
    """Reader for the price-index trading-hours table.

    Shares its page with :class:`TradingHoursStockIndexFuturesReader`; the two tables have the
    same header.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Indices* page (en-US).
    int_table : int
        The first table of the page.
    int_header_rows : int
        Two header rows.
    int_key_cols : int
        The ``contract`` and ``ticker`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_pmi_future"
    str_url = (
        "https://www.b3.com.br/en_us/solutions/platforms/puma-trading-system/"
        "for-members-and-traders/trading-hours/derivatives/indices/"
    )
    int_table = 0
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_PMI_FUTURE
    list_columns = DERIVATIVES_COLUMNS
