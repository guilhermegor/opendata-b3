"""Data contract — trading hours of the real-denominated interest-rate derivatives.

Page: *Interest rates*, first table (DI1 and the other rate contracts), under Trading hours >
Derivatives. The page's own table is the contract. A **full-column** contract; ``notes`` holds the
footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_REAL_DENOMINATED_INTEREST_RATES = FileContract(
    "Trading hours — real-denominated interest rates",
    "trading_hours_real_denominated_interest_rates",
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
