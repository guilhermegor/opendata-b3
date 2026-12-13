"""Trading hours of the US-dollar-denominated interest-rate derivatives, by contract.

Reads the second table of B3's *Taxas de juros* page (Horário de negociação > Derivativos): DDI and
the other dollar-rate contracts with the regular hours, the order cancellation windows, the
electronic call, the extended hours (T+0) and the after-hours (T+1).

Usage::

    from opendata_b3.platforms import TradingHoursUsdollarDenominatedInterestRatesFuturesReader

    df = TradingHoursUsdollarDenominatedInterestRatesFuturesReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_usdollar_denominated_interest_rates_futures import (  # noqa: E501
    TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms._derivatives_columns import USDOLLAR_INTEREST_COLUMNS
from opendata_b3.platforms.trading_hours_real_denominated_interest_rates import (
    TradingHoursRealDenominatedInterestRatesReader,
)


class TradingHoursUsdollarDenominatedInterestRatesFuturesReader(_BaseTradingHoursReader):
    """Reader for the US-dollar-denominated interest-rate trading-hours table.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Taxas de juros* page (pt-BR).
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

    str_source_key = "trading_hours_usdollar_denominated_interest_rates_futures"
    str_url = TradingHoursRealDenominatedInterestRatesReader.str_url
    int_table = 1
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES
    list_columns = USDOLLAR_INTEREST_COLUMNS
