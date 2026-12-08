"""Data contract — trading hours of the organised OTC market (balcão organizado).

Page: *Horário de negociação* > *Balcão organizado*, under the PUMA trading system. The page's own
table is the contract, a four-level header flattened by the reader; its one row is ``Todos os
ativos``. Column names are en-US although the page is pt-BR. ``-`` cells become NA. A
**full-column** contract; ``notes`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_OTC = FileContract(
    "Trading hours — organised OTC",
    "trading_hours_otc",
    (
        "market",
        "order_cancellation_start",
        "order_cancellation_end",
        "pre_opening_start",
        "pre_opening_end",
        "trading_start",
        "trading_end",
        "exercise_before_expiry_holder_start",
        "exercise_before_expiry_holder_end",
        "exercise_at_expiry_position_closing_start",
        "exercise_at_expiry_position_closing_end",
        "exercise_at_expiry_holder_start",
        "exercise_at_expiry_holder_end",
        "closing_call_start",
        "closing_call_end",
        "closing_call_cancellation_start",
        "closing_call_cancellation_end",
        "after_market_trading_start",
        "after_market_trading_end",
        "notes",
    ),
    (),
    bool_full_column=True,
)
