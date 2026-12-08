"""Data contract — trading hours of the equities market (Bolsa).

Page: *Horário de negociação* > *Mercado de ações (Bolsa)*, first table, under the PUMA trading
system. The page's own table is the contract; its header has three levels (the *After-Market*
group has a sub-group per window), which the reader flattens. Column names are en-US although the
page is pt-BR. The three *After-Market* windows and every ``-`` cell are kept (``-`` becomes NA).
A **full-column** contract; ``notes`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_STOCKS = FileContract(
    "Trading hours — stocks",
    "trading_hours_stocks",
    (
        "market",
        "order_cancellation_start",
        "order_cancellation_end",
        "pre_opening_start",
        "pre_opening_end",
        "trading_start",
        "trading_end",
        "closing_call_start",
        "closing_call_end",
        "after_market_order_cancellation_start",
        "after_market_order_cancellation_end",
        "after_market_trading_start",
        "after_market_trading_end",
        "after_market_closing_cancellation_start",
        "after_market_closing_cancellation_end",
        "notes",
    ),
    (),
    bool_full_column=True,
)
