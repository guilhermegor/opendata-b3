"""Data contract — after-market consolidated trades.

File: ``TradeInformationConsolidatedAfterHoursFile``.

The after-hours file has the same 15 columns, in the same order, as the regular-session
``TradeInformationConsolidatedFile`` (B3's *Glossário — Dados Públicos*, version 3). A real file of
2026-12-11 carries exactly these 15 columns, none undocumented.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_CONSOLIDATED_TRADES_AFTER_MKT = FileContract(
    "Consolidated Trades After Market",
    "bdi_consolidated_trades_after_mkt",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "ISIN",
        "SGMT_NM",
        "MIN_PRIC",
        "MAX_PRIC",
        "TRAD_AVRG_PRIC",
        "LAST_PRIC",
        "OSCN_PCTG",
        "ADJSTD_QT",
        "ADJSTD_QT_TAX",
        "REF_PRIC",
        "TRAD_QTY",
        "FIN_INSTRM_QTY",
        "NTL_FIN_VOL",
    ),
    (),
    bool_full_column=True,
)
