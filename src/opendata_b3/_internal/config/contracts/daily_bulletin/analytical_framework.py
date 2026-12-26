"""Data contract — BDI analytical framework of open positions (``AnalyticalFramework2``).

The *Quadro analítico das posições em aberto* table of the Boletim Diário do Mercado. Layout:
Glossário _Quadro Analítico BDI_ (01/07/2026),
checked against **live** ``AnalyticalFramework2`` responses (queried 2026-12-08); where the
document
names no columns, the names and PT labels come from the API's own table metadata.

Column names are the API's field names converted to ``UPPER_SNAKE_CASE`` by the BDI base.

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column
B3 adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column.
BDI_ANALYTICAL_FRAMEWORK = FileContract(
    "BDI Analytical Framework Of Open Positions",
    "bdi_analytical_framework",
    (
        "DATE_REF",
        "TCKR_SYMB",
        "ASST",
        "TIPO",
        "OPN_INTRST",
        "REF_VALUE",
    ),
    (),
    bool_full_column=True,
)
