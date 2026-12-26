"""BDI evolution of the indexes — one reader per layout of the ``INDEXES`` table.

Reads B3's ``INDEXES`` table from the Boletim Diário do Mercado (*Evolução dos índices*). Each
index child holds three leaf tables with different columns, so there are three readers, each
picking one leaf of every index by B3's label.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiIndexesClosingEvolutionReader

    df = BdiIndexesClosingEvolutionReader(date(2026, 12, 22)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_closing_evolution import (
    BDI_INDEXES_CLOSING_EVOLUTION,
    BDI_INDEXES_DAY_BEHAVIOR,
    BDI_INDEXES_SHARES_BEHAVIOR,
)
from opendata_b3.daily_bulletin._base_bdi_indexes_reader import (
    _LABEL_CLOSING,
    _LABEL_DAY,
    _LABEL_SHARES,
    _BaseBdiIndexesReader,
)


class BdiIndexesDayBehaviorReader(_BaseBdiIndexesReader):
    """Reader for each index's session prices (*Comportamento no Dia*), in points.

    One row per index: 33 on every session read (2026-11-27 to 2026-12-23), over 34 children
    (``IBOVESPA BR+`` came empty). The weighted average was null for ``BDRX``.

    Attributes
    ----------
    str_source_key : str
        ``"bdi_indexes_day_behavior"``.
    str_leaf_label : str
        ``"Comportamento no Dia"``.
    """

    str_source_key = "bdi_indexes_day_behavior"
    str_leaf_label = _LABEL_DAY
    cls_contract = BDI_INDEXES_DAY_BEHAVIOR
    dict_dtypes = {"INDEX_CODE": "string", "TCKR_SYMB": "string"}  # noqa: RUF012
    list_decimal_cols = (
        "OPEN_PRIC",
        "MIN_PRIC",
        "MAX_PRIC",
        "LAST_PRIC",
        "TRAD_AVRG_PRIC",
        "TRAD_AVRG_PRIC_POND",
    )


class BdiIndexesSharesBehaviorReader(_BaseBdiIndexesReader):
    """Reader for how each index's shares moved (*Comportamento das Ações*).

    One row per index. A count may be null. ``MNM_VALUE_YEAR`` and ``MXM_VALUE_YEAR`` are text,
    value and day together (``160538 - 02 JAN``), with no year, so they are not split.

    Attributes
    ----------
    str_source_key : str
        ``"bdi_indexes_shares_behavior"``.
    str_leaf_label : str
        ``"Comportamento das Ações"``.
    """

    str_source_key = "bdi_indexes_shares_behavior"
    str_leaf_label = _LABEL_SHARES
    cls_contract = BDI_INDEXES_SHARES_BEHAVIOR
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INDEX_CODE": "string",
        "TCKR_SYMB": "string",
        "ACT_NMBR_HIGH": "Int64",
        "ACT_NMBR_LOW": "Int64",
        "ACT_NMBR_STBL": "Int64",
        "NO_NGTTNS": "Int64",
        "TOTAL": "Int64",
        "MNM_VALUE_YEAR": "string",
        "MXM_VALUE_YEAR": "string",
    }


class BdiIndexesClosingEvolutionReader(_BaseBdiIndexesReader):
    """Reader for each index's change over eight periods (*Evolução dos Fechamentos*).

    One row per index. The values are fractions (``-0.0086`` is -0.86%), kept as the source
    writes them, binary noise included (``0.021400000000000002``).

    Attributes
    ----------
    str_source_key : str
        ``"bdi_indexes_closing_evolution"``.
    str_leaf_label : str
        ``"Evolução dos Fechamentos"``.
    """

    str_source_key = "bdi_indexes_closing_evolution"
    str_leaf_label = _LABEL_CLOSING
    cls_contract = BDI_INDEXES_CLOSING_EVOLUTION
    dict_dtypes = {"INDEX_CODE": "string", "TCKR_SYMB": "string"}  # noqa: RUF012
    list_decimal_cols = (
        "IN_DAY",
        "YESTERDAY",
        "IN_THE_WEEK",
        "IN_WEEK",
        "IN_THE_MONTH",
        "IN_MONTH",
        "IN_THE_YEAR",
        "IN_YEAR",
    )
