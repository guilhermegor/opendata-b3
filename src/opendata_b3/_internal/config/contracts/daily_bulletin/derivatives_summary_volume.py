"""Data contract — BDI derivatives volume summary (``DailyAverageDerivatives2``).

The derivatives market's contract volume in the Boletim Diário do Pregão, one row per period:
the session itself (*Dia*) and the daily average over the month, quarter, half-year and year,
each with its previous period, counted with and without mini contracts.

Layout: **inferred from the live payload** (session 2026-12-10); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own column labels (``friendlyNamePt``) are *Período* (on ``TckrSymb``),
*Total com minis*, *Total sem minis* and *Ordem*; the field names are kept as the source sends
them.

The source sends four named columns, and each row carries a fifth, unnamed value that is
``null`` on every row; the base trims it. ``COL_ORDER`` is the unique row position (1 to 9).

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on periods.
BDI_DERIVATIVES_SUMMARY_VOLUME = FileContract(
    "BDI Derivatives Summary Volume",
    "bdi_derivatives_summary_volume",
    (
        "TCKR_SYMB",
        "TOTAL_WITH_MINIS",
        "TOTAL_NO_MINIS",
        "COL_ORDER",
    ),
    (),
    bool_full_column=True,
)
