"""Data contract — trading hours of the equity-option exercise.

Page: *Horário de negociação* > *Mercado de ações (Bolsa)*, second table (*Exercício de Opções*).
The page's own table is the contract, a four-level header flattened by the reader. Column names are
the page's own pt-BR labels in UPPER_SNAKE. The positions-file column
(``..._ARQUIVO_DE_POSICOES_MAIS_IMBARQ``) is a one-hour window the page leaves without a start/end
split. A **full-column** contract; ``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers per cell
(the automatic exercise start carries one).
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_OPTIONS_EXERCISE = FileContract(
    "Trading hours — options exercise",
    "trading_hours_options_exercise",
    (
        "MERCADO",
        "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_INICIO",
        "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_FIM",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_INICIO",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_FIM",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ARQUIVO_DE_POSICOES_MAIS_IMBARQ",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_CONTRARY_EXERCISE_INICIO",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_CONTRARY_EXERCISE_FIM",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_AUTOMATICO_DE_POSICAO_TITULAR_INICIO",
        "INFERIDO_NOTAS_DE_RODAPE",
    ),
    (),
    bool_full_column=True,
)
