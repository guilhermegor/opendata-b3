"""Data contract — BDI most traded equities in the forward market (``Forward``).

The equities with the largest volume traded in the forward market (*mercado a termo*) in the
session, published in the Boletim Diário do Pregão: usually one row per asset, with
the maturity in days, the closing price, the quantity traded, the volume traded in BRL thousand and
a share in percent whose denominator B3 does not state.

Layout: **inferred from the live payload** (session 2026-12-09); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own labels (``friendlyNamePt``) describe four of them: *Ação*, *Prazo*,
*Volume (R$) mil* and *Participação (%)*. ``Cod``, ``Closing`` and ``TradQty`` are sent with an
empty label and flagged hidden (``hideColumn``) by the source, but they carry data on every row,
so they are kept.

The source sends seven named columns, and each row carries an eighth, unnamed value that is
``null`` on every row; the base trims it.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on equity tickers.
BDI_DERIVATIVES_FORWARDS_MOST_TRADED = FileContract(
    "BDI Derivatives Forwards Most Traded",
    "bdi_derivatives_forwards_most_traded",
    (
        "TCKR_SYMB",
        "COD",
        "TERM",
        "CLOSING",
        "TRAD_QTY",
        "VLM_TRADED_DAY",
        "PART",
    ),
    (),
    bool_full_column=True,
)
