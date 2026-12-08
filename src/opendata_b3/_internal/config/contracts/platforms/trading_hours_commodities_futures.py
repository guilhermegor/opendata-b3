"""Data contract — trading hours of the commodities derivatives.

Page: *Commodities*, under Trading hours > Derivatives of the PUMA trading system. B3 publishes no
glossary for it, so the page's own table is the contract: contract, ticker, regular hours and
after-hours (T+1), each with an opening and a closing time. The older reader this replaces kept
four columns and dropped the after-hours pair.

A **full-column** contract. ``notes`` holds the page's footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_COMMODITIES_FUTURES = FileContract(
    "Trading hours — commodities futures",
    "trading_hours_commodities_futures",
    (
        "contract",
        "ticker",
        "regular_opening",
        "regular_closing",
        "after_hours_opening",
        "after_hours_closing",
        "notes",
    ),
    (),
    bool_full_column=True,
)
