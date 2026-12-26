"""Data contract — BDI crop statistics, approved Conilon coffee lots (``CNLHarvestCoffeApprov``).

The certified Conilon coffee lots approved for delivery, grouped by crop (*safra*), published in
the Boletim Diário do Pregão: the total quantity, the lot counts by class
(two premium classes, base and non-standard) and the share in percent.

Layout: **inferido do payload ao vivo** (session 2026-12-09); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own labels (``friendlyNamePt``) are *Safra*, *Total*, *Ágio++*, *Agio+*,
*Base*, *Fora de padrão*, *Total* and *Participação (%)*; they are shifted against the field
names (``Agio`` is labelled "Ágio++", ``Base`` "Agio+", ``DesAgio`` "Base"), and the columns keep
the field names, as the source sends them.

The source sends eight named columns, and each row carries a ninth, unnamed value that is ``null``
on every row; the base trims it. ``TCKR_SYMB`` holds the crop (``2026/2027``), not a ticker; the
name is B3's own. ``TOTA`` and ``TOTAL`` are two distinct source columns.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on the crop.
BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON = FileContract(
    "BDI Derivatives Crop Statistics Coffee Conilon",
    "bdi_derivatives_crop_statistics_coffee_conilon",
    (
        "TCKR_SYMB",
        "TOTA",
        "AGIO",
        "BASE",
        "DES_AGIO",
        "NON_STANDARD",
        "TOTAL",
        "PERCE",
    ),
    (),
    bool_full_column=True,
)
