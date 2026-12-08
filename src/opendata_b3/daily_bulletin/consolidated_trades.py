"""Consolidated trades of the regular session — ``TradeInformationConsolidatedFile``.

B3's *Glossário — Dados Públicos* (version 3, 15/05/2023) layout: one row per instrument with the
day's price statistics, trade count, contract quantity and financial volume. Prices, the
oscillation and the volume are exact :class:`~decimal.Decimal`; the two counts are ``Int64``.

The download, the status line and the decimal-comma handling come from
:class:`~opendata_b3.daily_bulletin._base_consolidated_trades_reader._BaseConsolidatedTradesReader`,
which the after-market file reuses.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.consolidated_trades import (
    BDI_CONSOLIDATED_TRADES,
)
from opendata_b3.daily_bulletin._base_consolidated_trades_reader import (
    _BaseConsolidatedTradesReader,
)


class BdiConsolidatedTradesReader(_BaseConsolidatedTradesReader):
    """Reader for the consolidated trades file of one regular trading session."""

    str_source_key = "bdi_consolidated_trades"
    str_file_name = "TradeInformationConsolidatedFile"
    cls_contract = BDI_CONSOLIDATED_TRADES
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
