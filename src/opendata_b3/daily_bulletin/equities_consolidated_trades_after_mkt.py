"""BDI after-market equities trades — ``ConsolidatedTradesRVAfter``.

One row per instrument traded after the regular session, with the average price, the quantity
and the financial volume.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiEquitiesConsolidatedTradesAfterMktReader

    df = BdiEquitiesConsolidatedTradesAfterMktReader(date(2026, 12, 23)).read()

``_DTYPES``: Text columns, and the quantity as nullable Int64.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin import (
    equities_consolidated_trades_after_mkt as contract,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


_DTYPES = {
    "TCKR_SYMB": "str",
    "ISIN": "str",
    "SGMT_NM": "str",
    "MKT": "str",
    "FIN_INSTRM_QTY": "Int64",
}


class BdiEquitiesConsolidatedTradesAfterMktReader(_BaseBdiReader):
    """Reader for the BDI after-market equities trades (``ConsolidatedTradesRVAfter``).

    A **separate source** from the ``TradeInformationConsolidatedAfterHoursFile`` file: on the
    six sessions measured from 2026-12-08 to 2026-12-23 no ticker was in both.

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
        Average price and volume as exact :class:`decimal.Decimal`, with every digit B3 sends.
    """

    str_source_key = "bdi_equities_consolidated_trades_after_mkt"
    str_endpoint = "ConsolidatedTradesRVAfter"
    cls_contract = contract.BDI_EQUITIES_CONSOLIDATED_TRADES_AFTER_MKT
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = ("RPT_DT",)
    dict_dtypes = _DTYPES
    list_decimal_cols = ("TRAD_AVRG_PRIC", "NTL_FIN_VOL")
