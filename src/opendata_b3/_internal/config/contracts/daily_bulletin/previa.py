"""Data contract — BDI preview of the index portfolios (``Previa``).

*Prévia das carteiras teóricas de índices*, classification *Indicadores e informativos*. There is
**no B3 layout document** for this table, so the layout is the live payload (sessions 2026-12-01
to 2026-12-23), approved by the owner on 2026-12-26.

The payload is a tree two levels deep: one child per preview (three), each with one child per
index (34), all with the same five columns. ``PREVIEW`` and ``INDEX_CODE`` are added by the
reader from the children's ``friendlyName``; the other five are the API's names in
``UPPER_SNAKE_CASE``.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# No CNPJ column. Full-column: the whole header plus the reader's two columns.
BDI_PREVIA = FileContract(
    "BDI Previa",
    "bdi_previa",
    (
        "PREVIEW",
        "INDEX_CODE",
        "TCKR_SYMB",
        "STOCK",
        "CODE_TYPE",
        "QTY_THEORETICAL",
        "STOCK_PARTICIPATION",
    ),
    (),
    bool_full_column=True,
)
