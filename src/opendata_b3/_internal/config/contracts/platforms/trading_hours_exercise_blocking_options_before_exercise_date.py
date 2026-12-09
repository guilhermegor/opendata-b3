"""Data contract — exercise and blocking of options, before the exercise date.

Page: *Exercício e bloqueio de Opções*, first table, under Horário de negociação > Derivativos. The
page's own table is the contract. The two time columns are windows in one cell (``9:00 às 15:15``),
kept as text. A **full-column** contract; ``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers
per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE = FileContract(
    "Trading hours — exercise and blocking of options, before the exercise date",
    "trading_hours_exercise_blocking_options_before_exercise_date",
    (
        "CONTRATO",
        "CODIGO",
        "EXERCICIO",
        "COMPRA_PARA_BLOQUEIO_COM_RISCO_DE_EXERCICIO",
        "INFERIDO_NOTAS_DE_RODAPE",
    ),
    (),
    bool_full_column=True,
)
