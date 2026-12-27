"""Data contract — BDI cash-market greatest downsides (``InCashMarketBiggestLow``).

The day's largest losses in B3's cash (spot) market, as published in the Boletim Diário do Pregão:
one row per instrument, with its specification code, its price and its oscillation.

Layout: **inferred from the live payload** (session 2026-12-10); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own column labels (``friendlyNamePt``) are *Ação*, *Código*,
*Preço (R$)* and *Oscilação (%)*; the field names are kept as the source sends them, including
``OscillationDesc`` (the losses table's sort direction lives in its name).

The source sends four named columns, and each row carries a fifth, unnamed value that is ``null``
on every row; the base trims it.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.

No CNPJ column: this dataset keys on tickers.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_EQUITIES_GREATEST_DOWNSIDES = FileContract(
    "BDI Equities Greatest Downsides",
    "bdi_equities_greatest_downsides",
    ("TCKR_SYMB", "COD", "PRICE", "OSCILLATION_DESC"),
    (),
    bool_full_column=True,
)
