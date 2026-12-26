"""Trading hours of the stock-index derivatives, by contract.

Reads the second table of B3's *Índices* page (Horário de negociação > Derivativos): the Ibovespa,
Small Cap, S&P 500 and similar contracts with the regular hours, the order cancellation windows,
the electronic call, the extended hours (T+0) and the after-hours (T+1).

Usage::

    from opendata_b3.platforms import TradingHoursStockIndexFuturesReader

    df = TradingHoursStockIndexFuturesReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_stock_index_futures import (
    TRADING_HOURS_STOCK_INDEX_FUTURES,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms._derivatives_columns import DERIVATIVES_COLUMNS
from opendata_b3.platforms.trading_hours_pmi_future import TradingHoursPmiFutureReader


class TradingHoursStockIndexFuturesReader(_BaseTradingHoursReader):
    """Reader for the stock-index trading-hours table.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Índices* page (pt-BR).
    int_table : int
        The second table of the page.
    int_header_rows : int
        Two header rows.
    int_key_cols : int
        The ``CONTRATO`` and ``CODIGO`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_stock_index_futures"
    str_url = TradingHoursPmiFutureReader.str_url
    int_table = 1
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_STOCK_INDEX_FUTURES
    list_columns = DERIVATIVES_COLUMNS
