"""BDI composition of index portfolios — every B3 index portfolio in one frame.

Reads B3's ``PreviaQuadrimestral`` table from the Boletim Diário do Mercado (*Composição das
carteiras de índices*, classification *Indicadores e informativos*). The rows sit in one child
table per index, which the base walks; see
:attr:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader.tuple_child_cols`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiIndexesCompositionPortfoliosPreviewReader

    df = BdiIndexesCompositionPortfoliosPreviewReader(date(2026, 12, 22)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_composition_portfolios_preview import (  # noqa: E501
    BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiIndexesCompositionPortfoliosPreviewReader(_BaseBdiReader):
    """Reader for the BDI index portfolios (``PreviaQuadrimestral``).

    One row per index and ticker: 2,253 rows on every session read (2026-11-27 to 2026-12-23),
    over 31 filled indexes of 34 (``IBEP``, ``IBEE`` and ``IBEW`` came empty). ``INDEX_CODE`` is
    the child's ``friendlyName`` (``IBOVESPA``, ``IBXX``, ``AGFS``), B3's own index code, not the
    child's internal ``name`` (``OficialWalletIbrx``). Page 2 repeats page 1, so the table is
    single-page; the largest child had 217 rows.

    The payload carries no date column, and all 19 sessions sent identical rows: ``date_ref``
    says which session's response you read, not which day the participations refer to.

    Attributes
    ----------
    str_source_key : str
        ``"bdi_indexes_composition_portfolios_preview"``.
    str_endpoint : str
        ``"PreviaQuadrimestral"``.
    tuple_child_cols : tuple of str
        ``("INDEX_CODE",)``.
    """

    str_source_key = "bdi_indexes_composition_portfolios_preview"
    str_endpoint = "PreviaQuadrimestral"
    cls_contract = BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW
    tuple_child_cols = ("INDEX_CODE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INDEX_CODE": "string",
        "TCKR_SYMB": "string",
        "STOCK": "string",
        "CODE_TYPE": "string",
        "QTY_THEORETICAL": "Int64",
    }
    list_decimal_cols = ("STOCK_PARTICIPATION",)
