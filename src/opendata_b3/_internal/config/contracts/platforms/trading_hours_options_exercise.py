"""Data contract — trading hours of the equity-option exercise.

Page: *Horário de negociação* > *Mercado de ações (Bolsa)*, second table (*Exercício de Opções*).
The page's own table is the contract, a four-level header flattened by the reader. Column names
are en-US although the page is pt-BR. ``at_expiry_positions_file_imbarq`` is a one-hour window the
page leaves without a start/end split. A **full-column** contract; ``notes`` holds the footnote
markers per cell (the automatic exercise start carries one).
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_OPTIONS_EXERCISE = FileContract(
    "Trading hours — options exercise",
    "trading_hours_options_exercise",
    (
        "market",
        "before_expiry_manual_exercise_start",
        "before_expiry_manual_exercise_end",
        "at_expiry_manual_exercise_start",
        "at_expiry_manual_exercise_end",
        "at_expiry_positions_file_imbarq",
        "at_expiry_contrary_exercise_start",
        "at_expiry_contrary_exercise_end",
        "at_expiry_automatic_exercise_start",
        "notes",
    ),
    (),
    bool_full_column=True,
)
