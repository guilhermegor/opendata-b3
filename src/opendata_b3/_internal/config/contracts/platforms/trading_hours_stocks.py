"""Data contract — trading hours of the equities market (Bolsa).

Page: *Horário de negociação* > *Mercado de ações (Bolsa)*, first table, under the PUMA trading
system. The page's own table is the contract; its header has three levels (the *After-Market* group
has a sub-group per window), which the reader flattens. Column names are the page's own pt-BR
labels in UPPER_SNAKE. The three *After-Market* windows and every ``-`` cell are kept (``-``
becomes NA). A **full-column** contract; ``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers
per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_STOCKS = FileContract(
    "Trading hours — stocks",
    "trading_hours_stocks",
    (
        "MERCADO",
        "CANCELAMENTO_DE_OFERTAS_INICIO",
        "CANCELAMENTO_DE_OFERTAS_FIM",
        "PRE_ABERTURA_INICIO",
        "PRE_ABERTURA_FIM",
        "NEGOCIACAO_INICIO",
        "NEGOCIACAO_FIM",
        "CALL_DE_FECHAMENTO_INICIO",
        "CALL_DE_FECHAMENTO_FIM",
        "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO",
        "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_FIM",
        "AFTER_MARKET_NEGOCIACAO_INICIO",
        "AFTER_MARKET_NEGOCIACAO_FIM",
        "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO_2",
        "AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_FIM_2",
        "INFERIDO_NOTAS_DE_RODAPE",
    ),
    (),
    bool_full_column=True,
)
