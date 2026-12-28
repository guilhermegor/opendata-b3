"""BDI consolidated trades of exchange-listed derivatives — regular and after-hours sessions.

Reads B3's ``ConsolidatedTradesDerivatives`` and ``ConsolidatedTradesDerivativesAfter`` tables
from the Boletim Diário do Pregão: one row per derivative series for a trading session.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiConsolidatedTradesDerivativesReader

    df = BdiConsolidatedTradesDerivativesReader(date(2026, 12, 7)).read()

``_DTYPES``: Text columns, and counts as nullable Int64 (null on a series with no trade).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.consolidated_trades_derivatives import (
    BDI_CONSOLIDATED_TRADES_DERIVATIVES,
    BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER,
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
_DECIMALS = (
    "OPEN_PRIC",
    "MIN_PRIC",
    "MAX_PRIC",
    "TRAD_AVRG_PRIC",
    "LAST_PRIC",
    "OSC",
    "ADJSTD_QT",
    "VARTN_PTS",
    "ADJSTD_VAL_CTRCT",
    "BEST_BID_PRIC",
    "BEST_ASK_PRIC",
    "NTL_FIN_VOL",
)


class BdiConsolidatedTradesDerivativesReader(_BaseBdiReader):
    """Reader for the BDI consolidated derivatives trades (``ConsolidatedTradesDerivatives``).

    One row per exchange-listed derivative series (7 445 rows over 8 pages on 2026-12-07), most
    of them without a trade: price, quantity and volume columns are null there, while the
    adjustment columns stay filled. ``int_max_pages`` is ``None`` and ``str_sort`` is
    ``TckrSymb``, which is unique per row, so no row repeats or is lost across pages.

    This is a **separate source** from the ``TradeInformationConsolidated`` file, which covers
    every listed market where this table covers only derivatives. Trade values can differ
    slightly between the two, because each is a snapshot taken at a different time (on
    2026-12-07, ``NTL_FIN_VOL`` differed on 43 of 362 traded series present in both). The table
    also carries columns the file lacks (``OPEN_PRIC``, ``BEST_BID_PRIC``, ``BEST_ASK_PRIC``,
    ``VARTN_PTS``, ``ADJSTD_VAL_CTRCT``, ``PRVS_ADJSTD_QT``) and series without trades.

    The 22 columns come from a **live** response (2026-12-07), reconciled against B3's
    ``TradeInformationConsolidatedFileV3_PT`` glossary. ``OSC`` is the glossary's ``OscnPctg``;
    ``MKT`` is text (``FUTURE``, ``OPTIONS ON FUTURE``) although labelled a code by the API.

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

    str_source_key = "bdi_consolidated_trades_derivatives"
    str_endpoint = "ConsolidatedTradesDerivatives"
    cls_contract = BDI_CONSOLIDATED_TRADES_DERIVATIVES
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = ("RPT_DT",)
    dict_dtypes = _DTYPES  # noqa: RUF012 - declarative class-level config, matching the base
    list_decimal_cols = (*_DECIMALS, "ADJSTD_QT_TAX", "PRVS_ADJSTD_QT", "REF_PRIC")


class BdiConsolidatedTradesDerivativesAfterReader(_BaseBdiReader):
    """Reader for the BDI after-hours derivatives trades (``ConsolidatedTradesDerivativesAfter``).

    The non-regular session of the same derivatives: 53 rows on one page on 2026-12-07, only a
    handful with trades. ``str_sort`` is ``TckrSymb`` (unique per row).

    This is a **separate source** from the ``TradeInformationConsolidatedAfterHours`` file;
    trade values can differ slightly from it, since each is a snapshot taken at a different time
    (on 2026-12-07 the 53 rows present in both matched exactly). The table carries six columns
    the file lacks (``MKT``, ``OPEN_PRIC``, ``VARTN_PTS``, ``ADJSTD_VAL_CTRCT``,
    ``BEST_BID_PRIC``, ``BEST_ASK_PRIC``) and omits the file's ``ADJSTD_QT_TAX`` and
    ``REF_PRIC``. The 19 columns come from a **live** response (2026-12-07); ``OSC`` is the
    glossary's ``OscnPctg``.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    str_sort : str
        Sort sent as ``?sort=``.
    list_date_cols : tuple of str
        The report date, coerced to :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        Explicit types for every non-date, non-decimal column.
    list_decimal_cols : tuple of str
        Prices, adjustment, oscillation and volume as exact :class:`decimal.Decimal`.
    """

    str_source_key = "bdi_consolidated_trades_derivatives_after"
    str_endpoint = "ConsolidatedTradesDerivativesAfter"
    cls_contract = BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER
    str_sort = "TckrSymb"
    list_date_cols = ("RPT_DT",)
    dict_dtypes = _DTYPES  # noqa: RUF012 - declarative class-level config, matching the base
    list_decimal_cols = _DECIMALS
