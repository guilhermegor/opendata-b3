"""Trading hours of the exercise and blocking of options, before the exercise date.

Reads the first table of B3's *Exercício e bloqueio de Opções* page (Horário de negociação >
Derivativos): one row per option contract with the exercise window and the window to buy for
blocking with exercise risk, each a range in one cell (``9:00 às 15:15``).

Usage::

    from opendata_b3.platforms import TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader

    df = TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_exercise_blocking_options_before_exercise_date import (  # noqa: E501
    TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader


class TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader(_BaseTradingHoursReader):
    """Reader for the exercise-and-blocking table that applies before the exercise date.

    The windows are kept as the text the page prints (a range, not two times), so they are
    columns of text like the keys.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Exercício e bloqueio de Opções* page (pt-BR).
    int_table : int
        The first table of the page.
    int_header_rows : int
        One header row.
    int_key_cols : int
        The ``CONTRATO`` and ``CODIGO`` columns.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_exercise_blocking_options_before_exercise_date"
    str_url = (
        "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
        "para-participantes-e-traders/horario-de-negociacao/derivativos/exercicio-e-bloqueio-de-opcoes/"
    )
    int_table = 0
    int_header_rows = 1
    int_key_cols = 2
    cls_contract = TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE
    list_columns = (  # noqa: RUF012 - declarative class-level config
        ("CONTRATO", "Contrato"),
        ("CODIGO", "Código"),
        ("EXERCICIO", "Exercício"),
        (
            "COMPRA_PARA_BLOQUEIO_COM_RISCO_DE_EXERCICIO",
            "Compra para bloqueio com risco de exercício",
        ),
    )
