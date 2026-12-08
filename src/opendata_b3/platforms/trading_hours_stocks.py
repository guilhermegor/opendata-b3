"""Trading hours of the equities market (Bolsa), by market.

Reads the first table of B3's *Horário de negociação* > *Mercado de ações (Bolsa)* page: one
row per market (spot and fractional, forward, block trades, options, BDRs, ETFs, ...), with the
start and end of each window — order cancellation, pre-opening, trading, closing call and the three
*After-Market* windows. Times are text ``HH:MM``; ``-`` becomes NA; ``notes`` carries the
footnote markers.

Usage::

    from opendata_b3.platforms import TradingHoursStocksReader

    df = TradingHoursStocksReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import TRADING_HOURS_STOCKS
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader


_BASE = (
    "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
    "para-participantes-e-traders/horario-de-negociacao/"
)


class TradingHoursStocksReader(_BaseTradingHoursReader):
    """Reader for the equities trading-hours table.

    The page has a three-level header and the column names are en-US translations of its pt-BR
    labels, pinned in :attr:`list_columns` against the page's own text. The three *After-Market*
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
        The ``market`` column.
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
        ("market", "Mercado"),
        ("order_cancellation_start", "Cancelamento de Ofertas / Início"),
        ("order_cancellation_end", "Cancelamento de Ofertas / Fim"),
        ("pre_opening_start", "Pré-Abertura / Início"),
        ("pre_opening_end", "Pré-Abertura / Fim"),
        ("trading_start", "Negociação / Início"),
        ("trading_end", "Negociação / Fim"),
        ("closing_call_start", "Call de Fechamento / Início"),
        ("closing_call_end", "Call de Fechamento / Fim"),
        (
            "after_market_order_cancellation_start",
            "After-Market / Cancelamento de Ofertas / Início",
        ),
        ("after_market_order_cancellation_end", "After-Market / Cancelamento de Ofertas / Fim"),
        ("after_market_trading_start", "After-Market / Negociação / Início"),
        ("after_market_trading_end", "After-Market / Negociação / Fim"),
        (
            "after_market_closing_cancellation_start",
            "After-Market / Cancelamento de Ofertas / Início",
        ),
        ("after_market_closing_cancellation_end", "After-Market / Cancelamento de Ofertas / Fim"),
    )
