"""Data contract — B3 derivatives market, swap market rates (``TS{yymmdd}.ex_``).

Pinned to B3's layout document ``TaxaSwap.xls`` ("Layout Mercado de Derivativos - Taxas de Mercado
para Swaps"): a fixed-width text file of 72 characters per record. The 13 fields of the document
become 12 columns — the sign field (``Sinal da taxa teórica``) is folded into the signed
``THEORETICAL_RATE``. A live ``TS261204`` (30,589 records) matched the document on every width,
type and order, and no column is entirely null.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_SWAP_MARKET_RATES = FileContract(
    "Derivatives Market Swap Market Rates",
    "derivatives_market_swap_market_rates",
    (
        "TRANSACTION_ID",
        "TRANSACTION_COMPLEMENT",
        "RECORD_TYPE",
        "FILE_DATE",
        "FORWARD_CURVE_CODE",
        "RATE_CODE",
        "RATE_DESCRIPTION",
        "CALENDAR_DAYS",
        "DRAW_COUNT",
        "THEORETICAL_RATE",
        "VERTEX_TYPE",
        "VERTEX_CODE",
    ),
    (),
    bool_full_column=True,
)
