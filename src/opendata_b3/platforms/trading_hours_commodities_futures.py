"""Trading hours of the commodities derivatives, by contract.

Reads the table of B3's *Commodities* page (Horário de negociação > Derivativos): one row per
contract (futures, rollovers and options on coffee, cattle, ethanol, corn, gold and the like) with
the regular hours and the after-hours (T+1), each as an opening and a closing time.

Usage::

    from opendata_b3.platforms import TradingHoursCommoditiesFuturesReader

    df = TradingHoursCommoditiesFuturesReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_commodities_futures import (
    TRADING_HOURS_COMMODITIES_FUTURES,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader


class TradingHoursCommoditiesFuturesReader(_BaseTradingHoursReader):
    """Reader for the commodities trading-hours table.

    The after-hours (T+1) pair is part of the page and of this reader's output; the older reader
    kept only the contract, the ticker and the regular hours.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Commodities* page (pt-BR).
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

    str_source_key = "trading_hours_commodities_futures"
    str_url = (
        "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
        "para-participantes-e-traders/horario-de-negociacao/derivativos/commodities/"
    )
    int_table = 0
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_COMMODITIES_FUTURES
    list_columns = (  # noqa: RUF012 - declarative class-level config
        ("CONTRATO", "Contrato"),
        ("CODIGO", "Código"),
        ("NEGOCIACAO_NORMAL_INICIO", "Negociação Normal / Início"),
        ("NEGOCIACAO_NORMAL_FIM", "Negociação Normal / Fim"),
        (
            "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO",
            "Negociação After-hours (pregão D+1) / Início",
        ),
        ("NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_FIM", "Negociação After-hours (pregão D+1) / Fim"),
    )
