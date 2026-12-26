"""Data contract — BDI batch formation locations, Conilon coffee (``CNLDistrionCoffeLocation``).

Where the Conilon (Robusta) coffee lots are formed, one row per location, published in the
Boletim Diário do Pregão: the lot counts by class (two premium classes, base and
non-standard), the total and the share in percent.

Layout: **inferred from the live payload** (session 2026-12-09); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own labels (``friendlyNamePt``) are shifted against the field names
(``Agio`` is labelled "Ágio++", ``Base`` "Ágio+", ``DesAgio`` "Base"), the same shift as in the
Conilon crop statistics table, and the columns keep the field names, as the source sends them.

The source sends eight named columns, and each row carries a ninth, unnamed value that is ``null``
on every row; the base trims it. ``TCKR_SYMB`` holds the location (state, city, warehouse code and
operator, for example ``ES - LINHARES - 30045 - POLE ARMAZENS G``), not a ticker; the name is B3's
own. ``BATCH_QUANT`` is a header group in the payload (the parent of the count and share columns)
and is ``null`` on every row; it is kept: it is a source column.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on the location.
BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_CONILON_COFFEE = FileContract(
    "BDI Derivatives Production Batch Formation Coffee Conilon",
    "bdi_derivatives_production_batch_formation_conilon_coffee",
    (
        "TCKR_SYMB",
        "AGIO",
        "BASE",
        "DES_AGIO",
        "NON_STANDARD",
        "TOTAL",
        "PERCE",
        "BATCH_QUANT",
    ),
    (),
    bool_full_column=True,
)
