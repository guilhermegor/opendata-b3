"""Data contract — BDI valid lots for Arabica coffee settlement (``ValidLotsSettle``).

The lots of Arabica coffee fit for settling a futures contract (*Lotes válidos para a liquidação
de contratos - café Arábica*, classification *Indicadores e informativos*), published in the
Boletim Diário do Mercado: one row per expiration and discount tier ("vértice") of the session.

There is **no B3 layout document** for this table: the public-data glossary lists no PDF for it.
The layout is therefore **inferred from the live payload** (layout inferido do payload ao vivo,
sessions 2026-11-13 to 2026-12-10), the same payload that declares each column's field name,
Portuguese label and tooltip. The nine columns below are the header the API sends, in its order,
under its own identifiers.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base (``TckrSymb`` becomes ``TCKR_SYMB``, ``NonStandard`` becomes ``NON_STANDARD``), so each
column traces straight back to the payload. No column is renamed and none needs an ``INFERIDO_``
prefix: the source names every one it serves.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table counts lots, not entities.
BDI_DERIVATIVES_VALID_LOTS_SETTLEMENT_ARABICA_COFFEE_CONTRACTS = FileContract(
    "BDI Derivatives Valid Lots Settlement Arabica Coffee Contracts",
    "bdi_derivatives_valid_lots_settlement_arabica_coffee_contracts",
    (
        "TCKR",
        "TCKR_SYMB",
        "AGIO",
        "BASE",
        "DES_AGIO",
        "NON_STANDARD",
        "TOTAL",
        "PERCE",
        "PERCE_DESAGIO",
    ),
    (),
    bool_full_column=True,
)
