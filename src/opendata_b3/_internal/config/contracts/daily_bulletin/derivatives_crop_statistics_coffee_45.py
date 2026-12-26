"""Data contract — BDI crop statistics, approved coffee lots 4/5 (``HarvestCoffeApprov``).

The certified coffee lots approved for delivery, grouped by crop (*safra*), published in the
Boletim Diário do Pregão: the total quantity of the lot, the premium (*ágio*) and discount
(*deságio*) counts, the count at the base and the share in percent.

Layout: **inferred from the live payload** (session 2026-12-09); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own column labels (``friendlyNamePt``) and tooltips describe each column:
*Safra*, *Total*, *Ágio*, *Base*, *Deságio*, *Fora de padrão*, *Total* and *Participação (%)*.

The source sends eight named columns, and each row carries a ninth, unnamed value that is ``null``
on every row; the base trims it. ``TCKR_SYMB`` holds the crop (``2025/2026``), not a ticker; the
name is B3's own. ``TOTA`` and ``TOTAL`` are two distinct source columns. B3's tooltip
calls ``TOTAL`` the "total of premium and discount", but in the four rows measured (sessions
2026-12-09 and 2026-12-22) it also includes ``BASE``, and ``PERCE`` is ``TOTAL`` over ``TOTA``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on the crop.
BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45 = FileContract(
    "BDI Derivatives Crop Statistics Coffee 45",
    "bdi_derivatives_crop_statistics_coffee_45",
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
