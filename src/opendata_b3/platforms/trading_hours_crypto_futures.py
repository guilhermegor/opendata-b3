"""Trading hours of the cryptoasset derivatives, by contract.

Reads the table of B3's *Criptoativos* page (Horário de negociação > Derivativos): one row per
contract (Bitcoin, Ether, Solana futures, rollovers and options) with the regular hours, the order
cancellation windows, the electronic call and the extended hours (T+0).

Usage::

    from opendata_b3.platforms import TradingHoursCryptoFuturesReader

    df = TradingHoursCryptoFuturesReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_crypto_futures import (
    TRADING_HOURS_CRYPTO_FUTURES,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms._derivatives_columns import CRYPTO_COLUMNS


class TradingHoursCryptoFuturesReader(_BaseTradingHoursReader):
    """Reader for the cryptoasset trading-hours table.

    Unlike the other derivatives pages this one has no after-hours (T+1) window; the extended
    hours (T+0) pair, which the older reader dropped, is kept.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Criptoativos* page (pt-BR).
    int_table : int
        The page's only table.
    int_header_rows : int
        Two header rows.
    int_key_cols : int
        The ``CONTRATO`` and ``CODIGO`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_crypto_futures"
    str_url = (
        "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
        "para-participantes-e-traders/horario-de-negociacao/derivativos/criptoativos/"
    )
    int_table = 0
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_CRYPTO_FUTURES
    list_columns = CRYPTO_COLUMNS
