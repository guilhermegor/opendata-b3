"""Data contract — BDI composition of index portfolios (``PreviaQuadrimestral``).

*Composição das carteiras de índices*, classification *Indicadores e informativos*: the tickers
of every B3 index portfolio, with theoretical quantity and participation. There is **no B3 layout
document** for this table, so the layout is the live payload (sessions 2026-11-27 to
2026-12-23), approved by the owner on 2026-12-26.

The payload is a tree: the root has no rows and each of its 34 ``children`` is one index, all
with the same five columns. ``INDEX_CODE`` is added by the reader from the child's
``friendlyName``; the other five are the API's names in ``UPPER_SNAKE_CASE``.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# No CNPJ column. Full-column: the whole header plus the reader's INDEX_CODE.
BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW = FileContract(
    "BDI Indexes Composition Portfolios Preview",
    "bdi_indexes_composition_portfolios_preview",
    (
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
