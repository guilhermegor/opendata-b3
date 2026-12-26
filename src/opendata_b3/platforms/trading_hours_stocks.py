"""Trading hours of the equities market (Bolsa), by market.

Reads the first table of B3's *Horário de negociação* > *Mercado de ações (Bolsa)* page: one row
per market (spot and fractional, forward, block trades, options, BDRs, ETFs, ...), with the start
and end of each window — order cancellation, pre-opening, trading, closing call and the three
*After-Market* windows. Times are text ``HH:MM``; ``-`` becomes NA; ``INFERIDO_NOTAS_DE_RODAPE``
carries the footnote markers.

Usage::

    from opendata_b3.platforms import TradingHoursStocksReader

    df = TradingHoursStocksReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_stocks import (
    TRADING_HOURS_STOCKS,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader


_BASE = (
    "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
    "para-participantes-e-traders/horario-de-negociacao/"
)


class TradingHoursStocksReader(_BaseTradingHoursReader):
    """Reader for the equities trading-hours table.

    The page has a three-level header; the column names are its pt-BR labels in UPPER_SNAKE,
    pinned in :attr:`list_columns` against the page's own text. The three *After-Market*
    windows (order cancellation, trading, closing cancellation) are all kept; a reader that
    stopped at the closing call used to lose them.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Mercado de ações (Bolsa)* page.
    int_table : int
        The first table (the second is the options exercise).
    int_header_rows : int
        Three header rows.
    int_key_cols : int
        The ``MERCADO`` column.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_stocks"
    str_url = f"{_BASE}acoes/"
    int_table = 0
    int_header_rows = 3
    int_key_cols = 1
    cls_contract = TRADING_HOURS_STOCKS
    list_columns = (  # noqa: RUF012 - declarative class-level config
        ("MERCADO", "Mercado"),
        ("CANCELAMENTO_DE_OFERTAS_INICIO", "Cancelamento de Ofertas / Início"),
        ("CANCELAMENTO_DE_OFERTAS_FIM", "Cancelamento de Ofertas / Fim"),
        ("PRE_ABERTURA_INICIO", "Pré-Abertura / Início"),
        ("PRE_ABERTURA_FIM", "Pré-Abertura / Fim"),
        ("NEGOCIACAO_INICIO", "Negociação / Início"),
        ("NEGOCIACAO_FIM", "Negociação / Fim"),
        ("CALL_DE_FECHAMENTO_INICIO", "Call de Fechamento / Início"),
        ("CALL_DE_FECHAMENTO_FIM", "Call de Fechamento / Fim"),
        (
            "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO",
            "After-Market / Cancelamento de Ofertas / Início",
        ),
        (
            "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_FIM",
            "After-Market / Cancelamento de Ofertas / Fim",
        ),
        ("AFTER_MARKET_NEGOCIACAO_INICIO", "After-Market / Negociação / Início"),
        ("AFTER_MARKET_NEGOCIACAO_FIM", "After-Market / Negociação / Fim"),
        (
            "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO_2",
            "After-Market / Cancelamento de Ofertas / Início",
        ),
        (
            "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_FIM_2",
            "After-Market / Cancelamento de Ofertas / Fim",
        ),
    )
