"""Trading hours of the equity-option exercise, by market.

Reads the second table of B3's *Mercado de ações (Bolsa)* page (*Exercício de Opções*): one row per
option market, with the manual exercise window before and at expiry, the positions-file window
(IMBARQ), the contrary exercise window and the start of the automatic exercise.

Usage::

    from opendata_b3.platforms import TradingHoursOptionsExerciseReader

    df = TradingHoursOptionsExerciseReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_options_exercise import (
    TRADING_HOURS_OPTIONS_EXERCISE,
)
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader
from opendata_b3.platforms.trading_hours_stocks import TradingHoursStocksReader


_EXERCISE = "Exercício de Opções"
_MANUAL = "Exercício Manual de posição titular"


class TradingHoursOptionsExerciseReader(_BaseTradingHoursReader):
    """Reader for the option-exercise trading-hours table.

    Shares its page with :class:`TradingHoursStocksReader`. The positions-file column
    (``..._ARQUIVO_DE_POSICOES_MAIS_IMBARQ``) is a single column, as the page gives it no
    start/end split; the automatic exercise has only a start.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Mercado de ações (Bolsa)* page.
    int_table : int
        The second table of the page.
    int_header_rows : int
        Four header rows.
    int_key_cols : int
        The ``MERCADO`` column.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_options_exercise"
    str_url = TradingHoursStocksReader.str_url
    int_table = 1
    int_header_rows = 4
    int_key_cols = 1
    cls_contract = TRADING_HOURS_OPTIONS_EXERCISE
    list_columns = (  # noqa: RUF012 - declarative class-level config
        ("MERCADO", "Mercado"),
        (
            "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_INICIO",
            f"{_EXERCISE} / Antes do vencimento / {_MANUAL} / Início",
        ),
        (
            "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_FIM",
            f"{_EXERCISE} / Antes do vencimento / {_MANUAL} / Fim",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_INICIO",
            f"{_EXERCISE} / No vencimento / {_MANUAL} / Início",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_FIM",
            f"{_EXERCISE} / No vencimento / {_MANUAL} / Fim",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ARQUIVO_DE_POSICOES_MAIS_IMBARQ",
            f"{_EXERCISE} / No vencimento / Arquivo de Posições mais IMBARQ",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_CONTRARY_EXERCISE_INICIO",
            f"{_EXERCISE} / No vencimento / Contrary Exercise / Início",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_CONTRARY_EXERCISE_FIM",
            f"{_EXERCISE} / No vencimento / Contrary Exercise / Fim",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_AUTOMATICO_DE_POSICAO_TITULAR_INICIO",
            f"{_EXERCISE} / No vencimento / Exercício Automático de Posição Titular / Início",
        ),
    )
