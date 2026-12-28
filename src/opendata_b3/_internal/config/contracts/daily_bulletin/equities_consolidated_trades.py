"""Data contract — BDI consolidated equities trades (``ConsolidatedTradesEquities``).

*Negócios consolidados do pregão*, section *Resumo de ações*, of the Boletim Diário do Pregão:
one row per instrument, option exercises included.

The columns are the table's own, in the source's order, confirmed against live responses
(2026-12-08 to 2026-12-23). Definitions come from B3's glossary
``TradeInformationConsolidatedFileV3_PT`` (version 3, 15/05/2023); for the columns it does not
name (``Mkt``, ``OpenPric``, ``Osc``, ``PrvsAdjstdQt``, ``VartnPts``, ``AdjstdValCtrct``,
``BestBidPric``, ``BestAskPric``) the definition is the label the table shows.

**Full-column** contract: a missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped.

No CNPJ column.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_EQUITIES_CONSOLIDATED_TRADES = FileContract(
    "BDI Equities Consolidated Trades",
    "bdi_equities_consolidated_trades",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "ISIN",
        "SGMT_NM",
        "MKT",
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
        "TRAD_QTY",
        "FIN_INSTRM_QTY",
        "NTL_FIN_VOL",
    ),
    (),
    bool_full_column=True,
)
