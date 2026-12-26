"""Data contract — BDI electronic forward (``EletronicTerm``).

The electronic forward contracts (*Termo eletrônico*, classification *Derivativos de balcão*)
published in the Boletim Diário do Mercado: per session, one row per expiration, with the number
of trades and the volume in BRL and in USD.

There is **no B3 layout document** for this table. The only B3 document that mentions it, the
*Glossário Derivativos de balcão* (Dados Públicos, 05/10/2023), defines how the forward's
financial volume is computed (remaining base value times the forward rate, converted at the
BRL/USD quote of D-1) but lists no columns. The layout is therefore **inferred from the live
payload** (sessions 2026-11-13 to 2026-12-09), the same payload that declares each column's field
name, Portuguese label and English label. The five columns below are the header the API sends, in
its order, under its own identifiers.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base (``NmbrBusinesses`` becomes ``NMBR_BUSINESSES``), so each column traces straight back to the
payload. No column is renamed, and none needs an ``INFERIDO_`` prefix, since the source names
every one it serves.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table aggregates by expiration.
BDI_ELETRONIC_TERM = FileContract(
    "BDI Electronic Term",
    "bdi_eletronic_term",
    (
        "TCKR_SYMB",
        "DUE_DATE",
        "NMBR_BUSINESSES",
        "NATIONAL_VOL",
        "INTERNATIONAL_VOL",
    ),
    (),
    bool_full_column=True,
)
