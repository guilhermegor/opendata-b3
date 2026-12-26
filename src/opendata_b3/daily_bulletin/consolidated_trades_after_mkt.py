"""After-market consolidated trades — ``TradeInformationConsolidatedAfterHoursFile``.

Same 15-column layout as the regular-session file (see
:mod:`opendata_b3.daily_bulletin.consolidated_trades`): one row per instrument with the
after-hours price statistics, trade count, contract quantity and financial volume. The download
and the CSV envelope come from
:class:`~opendata_b3.daily_bulletin._base_consolidated_trades_reader._BaseConsolidatedTradesReader`.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.consolidated_trades_after_mkt import (
    BDI_CONSOLIDATED_TRADES_AFTER_MKT,
)
from opendata_b3.daily_bulletin._base_consolidated_trades_reader import (
    _BaseConsolidatedTradesReader,
)


class BdiConsolidatedTradesAfterMktReader(_BaseConsolidatedTradesReader):
    """Reader for the consolidated trades file of one after-market session."""

    str_source_key = "bdi_consolidated_trades_after_mkt"
    str_file_name = "TradeInformationConsolidatedAfterHoursFile"
    cls_contract = BDI_CONSOLIDATED_TRADES_AFTER_MKT
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "TCKR_SYMB": "string",
        "ISIN": "string",
        "SGMT_NM": "string",
        "TRAD_QTY": "Int64",
        "FIN_INSTRM_QTY": "Int64",
    }
    list_date_cols = ("RPT_DT",)
    list_decimal_cols = (
        "MIN_PRIC",
        "MAX_PRIC",
        "TRAD_AVRG_PRIC",
        "LAST_PRIC",
        "OSCN_PCTG",
        "ADJSTD_QT",
        "ADJSTD_QT_TAX",
        "REF_PRIC",
        "NTL_FIN_VOL",
    )
