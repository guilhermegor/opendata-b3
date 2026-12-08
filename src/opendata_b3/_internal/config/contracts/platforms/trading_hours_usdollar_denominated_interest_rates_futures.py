"""Data contract — trading hours of the US-dollar-denominated interest-rate derivatives.

Page: *Interest rates*, second table (DDI, FRC and the other dollar-rate contracts), under Trading
hours > Derivatives. The page's own table is the contract. A **full-column** contract; ``notes``
holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES = FileContract(
    "Trading hours — US-dollar-denominated interest rate futures",
    "trading_hours_usdollar_denominated_interest_rates_futures",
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
