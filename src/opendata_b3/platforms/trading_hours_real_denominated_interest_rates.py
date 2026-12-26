"""Trading hours of the real-denominated interest-rate derivatives, by contract.

Reads the first table of B3's *Taxas de juros* page (Horário de negociação > Derivativos): DI1 and
the other rate contracts with the regular hours, the order cancellation windows, the electronic
call, the extended hours (T+0) and the after-hours (T+1).

Usage::

    from opendata_b3.platforms import TradingHoursRealDenominatedInterestRatesReader

    df = TradingHoursRealDenominatedInterestRatesReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_real_denominated_interest_rates import (  # noqa: E501
    TRADING_HOURS_REAL_DENOMINATED_INTEREST_RATES,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms._derivatives_columns import DERIVATIVES_COLUMNS


class TradingHoursRealDenominatedInterestRatesReader(_BaseTradingHoursReader):
    """Reader for the real-denominated interest-rate trading-hours table.

    Shares its page with :class:`TradingHoursUsdollarDenominatedInterestRatesFuturesReader`.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Taxas de juros* page (pt-BR).
    int_table : int
        The first table of the page.
    int_header_rows : int
        Two header rows.
    int_key_cols : int
        The ``CONTRATO`` and ``CODIGO`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_real_denominated_interest_rates"
    str_url = (
        "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
        "para-participantes-e-traders/horario-de-negociacao/derivativos/taxas-de-juros/"
    )
    int_table = 0
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_REAL_DENOMINATED_INTEREST_RATES
    list_columns = DERIVATIVES_COLUMNS
