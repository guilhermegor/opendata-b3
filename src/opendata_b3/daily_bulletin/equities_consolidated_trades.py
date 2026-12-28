"""BDI consolidated equities trades — ``ConsolidatedTradesEquities``.

One row per instrument of the session's equities summary, option exercises included, with the
day's prices, best bid and ask, trade count, quantity and financial volume.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiEquitiesConsolidatedTradesReader

    df = BdiEquitiesConsolidatedTradesReader(date(2026, 12, 23)).read()

``_DTYPES``: Text columns, and counts as nullable Int64 (null on a row with no trade).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin import (
    equities_consolidated_trades as contract,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


_DTYPES = {
    "TCKR_SYMB": "str",
    "ISIN": "str",
    "SGMT_NM": "str",
    "MKT": "str",
    "TRAD_QTY": "Int64",
    "FIN_INSTRM_QTY": "Int64",
}


class BdiEquitiesConsolidatedTradesReader(_BaseBdiReader):
    """Reader for the BDI consolidated equities trades (``ConsolidatedTradesEquities``).

    A **separate source** from the ``TradeInformationConsolidatedFile`` file, which covers every
    listed market but not option exercises (``MKT`` ``12`` here).

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : None
        Read until the source returns an empty page.
    str_sort : str
        Sort sent as ``?sort=``; the ticker is unique per row.
    list_date_cols : tuple of str
        The report date, coerced to :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        Explicit types for every non-date, non-decimal column.
    list_decimal_cols : tuple of str
        Prices, adjustment, oscillation and volume as exact :class:`decimal.Decimal`.
    """

    str_source_key = "bdi_equities_consolidated_trades"
    str_endpoint = "ConsolidatedTradesEquities"
    cls_contract = contract.BDI_EQUITIES_CONSOLIDATED_TRADES
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = ("RPT_DT",)
    dict_dtypes = _DTYPES
    list_decimal_cols = (
        "OPEN_PRIC",
        "MIN_PRIC",
        "MAX_PRIC",
        "TRAD_AVRG_PRIC",
        "LAST_PRIC",
        "OSC",
        "ADJSTD_QT",
        "ADJSTD_QT_TAX",
        "PRVS_ADJSTD_QT",
        "REF_PRIC",
        "VARTN_PTS",
        "ADJSTD_VAL_CTRCT",
        "BEST_BID_PRIC",
        "BEST_ASK_PRIC",
        "NTL_FIN_VOL",
    )
