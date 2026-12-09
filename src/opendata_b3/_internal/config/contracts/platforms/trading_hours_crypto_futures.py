"""Data contract — trading hours of the cryptoasset derivatives.

Page: *Criptoativos*, under Horário de negociação > Derivativos. The page's own table is the
contract; it has no after-hours (T+1) window, only the extended-hours (T+0) one. A **full-column**
contract; ``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_CRYPTO_FUTURES = FileContract(
    "Trading hours — cryptoasset futures",
    "trading_hours_crypto_futures",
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
        "INFERIDO_NOTAS_DE_RODAPE",
    ),
    (),
    bool_full_column=True,
)
