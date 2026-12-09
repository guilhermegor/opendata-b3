"""Data contract — trading hours of the US-dollar-denominated interest-rate derivatives.

Page: *Taxas de juros*, second table (DDI, FRC and the other dollar-rate contracts), under Horário
de negociação > Derivativos. The page's own table is the contract. A **full-column** contract;
``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES = FileContract(
    "Trading hours — US-dollar-denominated interest rate futures",
    "trading_hours_usdollar_denominated_interest_rates_futures",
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
