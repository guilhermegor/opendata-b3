"""Data contracts — BDI evolution of the indexes (``INDEXES``).

*Evolução dos índices*, classification *Indicadores e informativos*. There is **no B3 layout
document** for this table, so the layout is the live payload (sessions 2026-11-27 to
2026-12-23), approved by the owner on 2026-12-26.

The payload is a tree: one child per index (34), each with three leaf tables of different
layouts. There is one contract per layout, each holding ``INDEX_CODE`` (added by the reader from
the index child's ``friendlyName``) followed by the leaf's whole header in ``UPPER_SNAKE_CASE``.

``BDI_INDEXES_DAY_BEHAVIOR``: Leaf "Comportamento no Dia".

``BDI_INDEXES_SHARES_BEHAVIOR``: Leaf "Comportamento das Ações".

``BDI_INDEXES_CLOSING_EVOLUTION``: Leaf "Evolução dos Fechamentos".
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_INDEXES_DAY_BEHAVIOR = FileContract(
    "BDI Indexes Day Behavior",
    "bdi_indexes_day_behavior",
    (
        "INDEX_CODE",
        "TCKR_SYMB",
        "OPEN_PRIC",
        "MIN_PRIC",
        "MAX_PRIC",
        "LAST_PRIC",
        "TRAD_AVRG_PRIC",
        "TRAD_AVRG_PRIC_POND",
    ),
    (),
    bool_full_column=True,
)

BDI_INDEXES_SHARES_BEHAVIOR = FileContract(
    "BDI Indexes Shares Behavior",
    "bdi_indexes_shares_behavior",
    (
        "INDEX_CODE",
        "TCKR_SYMB",
        "ACT_NMBR_HIGH",
        "ACT_NMBR_LOW",
        "ACT_NMBR_STBL",
        "NO_NGTTNS",
        "TOTAL",
        "MNM_VALUE_YEAR",
        "MXM_VALUE_YEAR",
    ),
    (),
    bool_full_column=True,
)

BDI_INDEXES_CLOSING_EVOLUTION = FileContract(
    "BDI Indexes Closing Evolution",
    "bdi_indexes_closing_evolution",
    (
        "INDEX_CODE",
        "TCKR_SYMB",
        "IN_DAY",
        "YESTERDAY",
        "IN_THE_WEEK",
        "IN_WEEK",
        "IN_THE_MONTH",
        "IN_MONTH",
        "IN_THE_YEAR",
        "IN_YEAR",
    ),
    (),
    bool_full_column=True,
)
