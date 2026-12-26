"""Trading hours of the exercise and blocking of options, on and after the exercise date.

Reads the second table of B3's *Exercício e bloqueio de Opções* page (Horário de negociação >
Derivativos): one row per option contract with the exercise window (``Automático`` or a range such
as ``9:00 às 16:00``) and the blocking windows without exercise risk and for the holder.

Usage::

    from opendata_b3.platforms import TradingHoursExerciseBlockingOptionsAfterExerciseDateReader

    df = TradingHoursExerciseBlockingOptionsAfterExerciseDateReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_exercise_blocking_options_after_exercise_date import (  # noqa: E501
    TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_AFTER_EXERCISE_DATE,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms.trading_hours_exercise_blocking_options_before_exercise_date import (
    TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader,
)


class TradingHoursExerciseBlockingOptionsAfterExerciseDateReader(_BaseTradingHoursReader):
    """Reader for the exercise-and-blocking table that applies on and after the exercise date.

    The windows stay text, because the page mixes ``Automático``, ranges and ``-`` in one column.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Exercício e bloqueio de Opções* page (pt-BR).
    int_table : int
        The second table of the page.
    int_header_rows : int
        Two header rows.
    int_key_cols : int
        The ``CONTRATO`` and ``CODIGO`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_exercise_blocking_options_after_exercise_date"
    str_url = TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader.str_url
    int_table = 1
    int_header_rows = 2
    int_key_cols = 2
    cls_contract = TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_AFTER_EXERCISE_DATE
    list_columns = (  # noqa: RUF012 - declarative class-level config
        ("CONTRATO", "Contrato"),
        ("CODIGO", "Código"),
        ("EXERCICIO", "Exercício"),
        (
            "COMPRA_PARA_BLOQUEIO_COM_RISCO_DE_EXERCICIO",
            "Compra para bloqueio / Com risco de exercício",
        ),
        ("COMPRA_PARA_BLOQUEIO_TITULARIDADE", "Compra para bloqueio / Titularidade"),
    )
