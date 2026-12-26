"""Data contract — BDI most traded call options (``OptionsPurshase``).

The call options (*opções de compra*) with the largest traded volume in the session, published in
the Boletim Diário do Pregão: one row per option series, with its expiry, strike price, the
volume traded in BRL thousand and its share of the total.

Layout: **inferred from the live payload** (session 2026-12-09); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own column labels (``friendlyNamePt``) describe each column: *Opções*,
*Vencimento*, *Preço exercício (R$)*, *Volume (R$) mil* and *Participação (%)*.

The source sends five named columns, and each row carries a sixth, unnamed value that is ``null``
on every row; the base trims it. The endpoint name is B3's own spelling, ``OptionsPurshase``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on option tickers.
BDI_DERIVATIVES_CALLS_MOST_TRADED = FileContract(
    "BDI Derivatives Calls Most Traded",
    "bdi_derivatives_calls_most_traded",
    (
        "TCKR_SYMB",
        "DUE_DATE",
        "EXER_PRIC",
        "VLM_TRADED_DAY",
        "PART",
    ),
    (),
    bool_full_column=True,
)
