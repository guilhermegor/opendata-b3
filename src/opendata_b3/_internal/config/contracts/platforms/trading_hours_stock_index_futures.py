"""Data contract — trading hours of the stock-index derivatives.

Page: *Índices*, second table (Ibovespa, Small Cap, S&P 500 and the like), under Horário de
negociação > Derivativos. The page's own table is the contract. A **full-column** contract;
``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_STOCK_INDEX_FUTURES = FileContract(
    "Trading hours — stock index futures",
    "trading_hours_stock_index_futures",
    (
        "CONTRATO",
        "CODIGO",
        "NEGOCIACAO_NORMAL_INICIO",
        "NEGOCIACAO_NORMAL_FIM",
        "CANCELAMENTO_DE_OFERTAS_INICIO",
        "CANCELAMENTO_DE_OFERTAS_FIM",
        "CALL_ELETRONICO_INICIO",
        "CANCELAMENTO_DE_OFERTAS_INICIO_2",
        "CANCELAMENTO_DE_OFERTAS_FIM_2",
        "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO",
        "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_FIM",
        "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO",
        "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_FIM",
        "INFERIDO_NOTAS_DE_RODAPE",
    ),
    (),
    bool_full_column=True,
)
