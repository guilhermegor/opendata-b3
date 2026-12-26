"""Data contract — B3 FX market, net settled volume (``CV{yymmdd}``).

Pinned to B3's layout document "Layout Mercado de Câmbio - Volume Líquido Compensado"
(``Cvaammdd.xls``): 5 fixed-width fields, 50 characters per record. A live ``CV261207`` matched.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


FX_MARKET_NET_SETTLED_VOLUME = FileContract(
    "FX Market Net Settled Volume",
    "fx_market_net_settled_volume",
    (
        "IDENTIFICACAO_DA_TRANSACAO",
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "DATA_DE_LIQUIDACAO",
        "VALOR_LIQUIDO_COMPENSADO_EM_US",
        "VALOR_LIQUIDO_COMPENSADO_EM_R",
    ),
    (),
    bool_full_column=True,
)
