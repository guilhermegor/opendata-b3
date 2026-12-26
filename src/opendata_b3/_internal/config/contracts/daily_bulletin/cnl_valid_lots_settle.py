"""Data contract — BDI valid lots for Conilon coffee settlement (``CNLValidLotsSettle``).

The lots of Conilon (robusta) coffee fit for settling a futures contract (*Lotes válidos para a
liquidação de contratos - café Conilon*, classification *Indicadores e informativos*), published
in the Boletim Diário do Mercado: one row per expiration and discount tier ("vértice") of the
session.

There is **no B3 layout document** for this table: the public-data glossary page lists no PDF for
it (nor for its Arabica sibling, ``ValidLotsSettle``). The layout is therefore **inferred from the
live payload** (sessions 2026-11-11 to 2026-12-09), the same payload that declares each column's
field name, Portuguese label and tooltip. The eight columns below are the header the API sends,
in its order, under its own identifiers.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base (``TckrSymb`` becomes ``TCKR_SYMB``, ``DesAgio`` becomes ``DES_AGIO``), so each column
traces straight back to the payload. No column is renamed, though three field names disagree
with their own labels (see the reader's docstring); and no column needs an ``INFERIDO_`` prefix,
since the source names every one it serves.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table counts lots, not entities.
BDI_CNL_VALID_LOTS_SETTLE = FileContract(
    "BDI CNL Valid Lots Settle",
    "bdi_cnl_valid_lots_settle",
    (
        "TCKR",
        "TCKR_SYMB",
        "AGIO",
        "BASE",
        "DES_AGIO",
        "TOTAL",
        "PERCE",
        "PERCE_DESAGIO",
    ),
    (),
    bool_full_column=True,
)
