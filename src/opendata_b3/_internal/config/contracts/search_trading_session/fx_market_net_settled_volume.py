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
        "TRANSACTION_ID",
        "FILE_DATE",
        "SETTLEMENT_DATE",
        "NET_SETTLED_USD",
        "NET_SETTLED_BRL",
    ),
    (),
    bool_full_column=True,
)
