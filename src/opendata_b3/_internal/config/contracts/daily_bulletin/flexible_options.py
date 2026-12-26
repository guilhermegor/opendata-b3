"""Data contract — BDI flexible options (``FlexibleOptions``).

The flexible options (*Opções flexíveis*, classification *Derivativos de balcão*) published in
the Boletim Diário do Mercado: per session, one row per option series (instrument code, option
type, description and expiration), with the number of trades, the volume in BRL, the average
premium and the average strike price.

There is **no B3 layout document** for this table. The API's own description links the
*Glossário do BDI* (``Glossario do BDI_v3.pdf``, the *Glossário Derivativos de balcão* of Dados
Públicos, 05/10/2023), but that document only defines how the financial volume is computed (for an
option, remaining quantity times strike price, converted at the BRL quote of D-1 when the
underlying is in foreign currency) and lists no columns. The layout is therefore **inferred from
the live payload** (sessions 2026-11-19 to 2026-12-09), the same payload that declares each
column's field name, Portuguese label and English label. The eight columns below are the header
the API sends, in its order, under its own identifiers.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base (``OptionNeg`` becomes ``OPTION_NEG``), so each column traces straight back to the payload.
No column is renamed, and none needs an ``INFERIDO_`` prefix, since the source names every one it
serves.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table aggregates by series.
BDI_FLEXIBLE_OPTIONS = FileContract(
    "BDI Flexible Options",
    "bdi_flexible_options",
    (
        "TCKR_SYMB",
        "OPTION_TYPE",
        "OPTION_NEG",
        "DUE_DATE",
        "NMBR_BUSINESSES",
        "NATIONAL_VOL",
        "AVRG_PREMIUM",
        "AVRG_PRICE",
    ),
    (),
    bool_full_column=True,
)
