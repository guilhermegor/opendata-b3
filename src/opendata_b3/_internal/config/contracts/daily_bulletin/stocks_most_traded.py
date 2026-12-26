"""Data contract — BDI Stocks Most Traded (``InCash``).

The table of the most traded assets of B3's cash (spot) market in the Boletim Diário do Pregão.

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
BDI_STOCKS_MOST_TRADED = FileContract(
    "BDI Stocks Most Traded",
    "bdi_stocks_most_traded",
    ("TCKR_SYMB", "COD", "VLM_TRADED_DAY", "PARTICIPATION"),
    (),
    bool_full_column=True,
)
