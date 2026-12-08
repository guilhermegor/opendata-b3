"""Trading hours of the foreign-exchange derivatives, by contract.

Reads the table of B3's *Foreign exchange and Dollar Spot* page (Trading hours > Derivatives): one
row per contract (dollar and other currency futures, rollovers, options) with the regular hours,
the order cancellation windows, the electronic call, the extended hours (T+0) and the after-hours
(T+1).

Usage::

    from opendata_b3.platforms import TradingHoursExchangeRateFuturesReader

    df = TradingHoursExchangeRateFuturesReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import TRADING_HOURS_EXCHANGE_RATE_FUTURES
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms._derivatives_columns import DERIVATIVES_COLUMNS


class TradingHoursExchangeRateFuturesReader(_BaseTradingHoursReader):
    """Reader for the foreign-exchange trading-hours table.

    The extended-hours (T+0) and after-hours (T+1) pairs are kept; the older reader stopped at
    the order cancellation after the electronic call. Some rollover rows have no ticker on the
    page; ``ticker`` is then NA.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Foreign exchange and Dollar Spot* page (en-US).
    int_table : int
        The page's only table.
    int_header_rows : int
        Two header rows.
    int_key_cols : int
        The ``contract`` and ``ticker`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_exchange_rate_futures"
    str_url = (
        "https://www.b3.com.br/en_us/solutions/platforms/puma-trading-system/"
        "for-members-and-traders/trading-hours/derivatives/foreign-exchange-and-dollar-spot/"
    )
    int_table = 0
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_EXCHANGE_RATE_FUTURES
    list_columns = DERIVATIVES_COLUMNS
