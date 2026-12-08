"""Data contract — BDI analytical framework of open positions (``AnalyticalFramework2``).

The *Quadro analítico das posições em aberto* table of the Boletim Diário do Mercado. Layout:
Glossário _Quadro Analítico BDI_ (01/07/2026),
checked against **live** ``AnalyticalFramework2`` responses (queried 2026-12-08); where the
document
names no columns, the names and PT labels come from the API's own table metadata.

Column names are the API's field names converted to ``UPPER_SNAKE_CASE`` by the BDI base,
except the renamed field (see the reader).

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, and ``bool_full_column=True``, so a B3-*added* column surfaces as drift.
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
        "MARKET",
        "ASST",
        "TIPO",
        "OPN_INTRST",
        "REF_VALUE",
    ),
    (),
    bool_full_column=True,
)
