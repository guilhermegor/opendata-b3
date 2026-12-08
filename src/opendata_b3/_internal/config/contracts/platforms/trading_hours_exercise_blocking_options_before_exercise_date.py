"""Data contract — exercise and blocking of options, before the exercise date.

Page: *Exercise and blocking of options*, first table, under Trading hours > Derivatives. The
page's own table is the contract. The two time columns are windows in one cell (``9:00 - 15:15``),
kept as text. A **full-column** contract; ``notes`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE = FileContract(
    "Trading hours — exercise and blocking of options, before the exercise date",
    "trading_hours_exercise_blocking_options_before_exercise_date",
    (
        "contract",
        "ticker",
        "exercise",
        "blocking_purchase_with_exercise_risk",
        "notes",
    ),
    (),
    bool_full_column=True,
)
