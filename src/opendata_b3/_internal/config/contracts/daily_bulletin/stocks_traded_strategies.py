"""Data contract — BDI Stocks Traded Strategies (``NegotiStrategi``).

Layout: **inferred from the live payload** (19 sessions, 2026-11-27 to 2026-12-23), approved by
the repository owner; B3 publishes no document for this table. Column names are B3's field
codes in ``UPPER_SNAKE_CASE``. ``SPREAD`` is the header that groups ``MAXI`` and ``MINI``; it
is null on every row measured.

This is a **full-column** contract.

No CNPJ column in this dataset.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_STOCKS_TRADED_STRATEGIES = FileContract(
    "BDI Stocks Traded Strategies",
    "bdi_stocks_traded_strategies",
    (
        "ID_SER",
        "TCKR_SYMB",
        "SPECIFICATION",
        "ASSET",
        "MARKET",
        "PEXERC",
        "DUE_DATE",
        "MAXI",
        "MINI",
        "QTDE",
        "NNEG",
        "FINANCIAL_VOL",
        "SPREAD",
    ),
    (),
    bool_full_column=True,
)
