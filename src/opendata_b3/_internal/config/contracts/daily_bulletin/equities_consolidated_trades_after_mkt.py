"""Data contract — BDI after-market equities trades (``ConsolidatedTradesRVAfter``).

*Negócios consolidados do pregão não regular*, section *Resumo de ações*, of the Boletim Diário
do Pregão: one row per instrument traded after the regular session.

The columns are the table's own, in the source's order, confirmed against live responses
(2026-12-08 to 2026-12-23). Definitions come from B3's glossary
``TradeInformationConsolidatedAfterHoursFileV3_PT`` (version 3, 15/05/2023), which does not name
``Mkt``; its definition is the label the table shows.

**Full-column** contract: a missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped.

No CNPJ column.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_EQUITIES_CONSOLIDATED_TRADES_AFTER_MKT = FileContract(
    "BDI Equities Consolidated Trades After Market",
    "bdi_equities_consolidated_trades_after_mkt",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "ISIN",
        "SGMT_NM",
        "MKT",
        "TRAD_AVRG_PRIC",
        "FIN_INSTRM_QTY",
        "NTL_FIN_VOL",
    ),
    (),
    bool_full_column=True,
)
