"""Data contract — exercise and blocking of options, on and after the exercise date.

Page: *Exercise and blocking of options*, second table, under Trading hours > Derivatives. The
page's own table is the contract. ``exercise`` is ``Automatic`` or a window in one cell
(``9:00 - 16:00``), kept as text. A **full-column** contract; ``notes`` holds the footnote
markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_AFTER_EXERCISE_DATE = FileContract(
    "Trading hours — exercise and blocking of options, after the exercise date",
    "trading_hours_exercise_blocking_options_after_exercise_date",
    (
        "contract",
        "ticker",
        "exercise",
        "blocking_without_exercise_risk",
        "blocking_holder",
        "notes",
    ),
    (),
    bool_full_column=True,
)
