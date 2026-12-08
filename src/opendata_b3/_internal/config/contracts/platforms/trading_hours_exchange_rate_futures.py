"""Data contract — trading hours of the foreign-exchange derivatives.

Page: *Foreign exchange and Dollar Spot*, under Trading hours > Derivatives. The page's own table
is the contract, read from its two-level header. It carries the extended-hours (T+0) and
after-hours (T+1) windows the older reader dropped. A **full-column** contract; ``notes`` holds
the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_EXCHANGE_RATE_FUTURES = FileContract(
    "Trading hours — exchange rate futures",
    "trading_hours_exchange_rate_futures",
    (
        "contract",
        "ticker",
        "regular_opening",
        "regular_closing",
        "order_cancellation_opening",
        "order_cancellation_closing",
        "electronic_call_opening",
        "post_call_cancellation_opening",
        "post_call_cancellation_closing",
        "extended_hours_opening",
        "extended_hours_closing",
        "after_hours_opening",
        "after_hours_closing",
        "notes",
    ),
    (),
    bool_full_column=True,
)
