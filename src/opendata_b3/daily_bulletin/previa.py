"""BDI preview of the index portfolios — every preview and index in one frame.

Reads B3's ``Previa`` table from the Boletim Diário do Mercado (*Prévia das carteiras teóricas de
índices*). The rows sit two levels of ``children`` down (preview, then index), which the base
walks; see :attr:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader.tuple_child_cols`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiPreviaReader

    df = BdiPreviaReader(date(2026, 12, 22)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.previa import BDI_PREVIA
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiPreviaReader(_BaseBdiReader):
    """Reader for the BDI preview of the index portfolios (``Previa``).

    One row per preview, index and ticker. ``PREVIEW`` is B3's label of the preview
    (``1ª Prévia dos Índices``) and ``INDEX_CODE`` its label of the index (``IBOVESPA``).
    Of the sessions read (2026-12-01 to 2026-12-23) each had rows in one preview only: the
    first until 2026-12-15 (2,008 rows), the second from 2026-12-16 (2,209 rows).

    No sum is checked: many portfolios do not sum to 100 (as low as 89.7852).

    Attributes
    ----------
    str_source_key : str
        ``"bdi_previa"``.
    str_endpoint : str
        ``"Previa"``.
    tuple_child_cols : tuple of str
        ``("PREVIEW", "INDEX_CODE")``.
    """

    str_source_key = "bdi_previa"
    str_endpoint = "Previa"
    cls_contract = BDI_PREVIA
    tuple_child_cols = ("PREVIEW", "INDEX_CODE")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "PREVIEW": "string",
        "INDEX_CODE": "string",
        "TCKR_SYMB": "string",
        "STOCK": "string",
        "CODE_TYPE": "string",
        "QTY_THEORETICAL": "Int64",
    }
    list_decimal_cols = ("STOCK_PARTICIPATION",)
