"""Data contract — BDI Equities Greatest Upsides (``InCashMarketBiggestHighs``).

The table of the largest gains in B3's cash (spot) market in the Boletim Diário do Pregão.

Layout: **inferred from the live payload** (19 sessions, 2026-11-27 to 2026-12-23); B3 publishes no
document for this table. Column names are the API's field names converted to ``UPPER_SNAKE_CASE``
by the BDI base. Each row carries a fifth, unnamed value, ``null`` on every row measured, which
the base trims.

This is a **full-column** contract: ``tuple_required`` pins the source's four columns, in order.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on tickers.
BDI_EQUITIES_GREATEST_UPSIDES = FileContract(
    "BDI Equities Greatest Upsides",
    "bdi_equities_greatest_upsides",
    ("TCKR_SYMB", "COD", "PRICE", "OSCILLATION"),
    (),
    bool_full_column=True,
)
