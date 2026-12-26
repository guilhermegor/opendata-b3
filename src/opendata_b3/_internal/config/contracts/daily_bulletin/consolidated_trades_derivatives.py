"""Data contracts — BDI consolidated exchange-derivatives trades, regular and after-hours.

``ConsolidatedTradesDerivatives`` (*Negócios consolidados do pregão*) and
``ConsolidatedTradesDerivativesAfter`` (*Negócios consolidados do pregão não regular*) of the
Boletim Diário do Pregão: one row per exchange-listed derivative series, with the price range,
the adjustment, the best bid and ask, and the traded quantity and volume.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base, so ``TckrSymb`` is declared here as ``TCKR_SYMB``.

Names are confirmed against **live** responses (2026-12-07) and reconciled against B3's
``TradeInformationConsolidatedFileV3_PT`` and ``...AfterHoursFileV3_PT`` glossaries, which cover
the equivalent *file* and list 15 columns. The API sends ``OSC`` where the glossary says
``OscnPctg`` and adds ``MKT``, ``OPEN_PRIC``, ``VARTN_PTS``, ``ADJSTD_VAL_CTRCT``,
``BEST_BID_PRIC`` and ``BEST_ASK_PRIC`` (and ``PRVS_ADJSTD_QT`` on the regular table). The
after-hours table lacks ``ADJSTD_QT_TAX``, ``PRVS_ADJSTD_QT`` and ``REF_PRIC``.

Both are **full-column** contracts: ``tuple_required`` pins the source's complete header, in the
source's order. A missing column raises ``ContractError`` on read; a column B3 adds flows through
to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column.
BDI_CONSOLIDATED_TRADES_DERIVATIVES = FileContract(
    "BDI Consolidated Trades Derivatives",
    "bdi_consolidated_trades_derivatives",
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

BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER = FileContract(
    "BDI Consolidated Trades Derivatives After Hours",
    "bdi_consolidated_trades_derivatives_after",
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
