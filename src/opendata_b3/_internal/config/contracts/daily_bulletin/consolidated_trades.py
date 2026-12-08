"""Data contract — consolidated trades (``TradeInformationConsolidatedFile``).

Pinned to B3's *Glossário — Dados Públicos* ("Negócios Consolidados do Pregão (Listados)",
version 3,
15/05/2023, ``TradeInformationConsolidatedFileV3_PT.pdf``): the 15 columns of the
glossary, in file order, under ``UPPER_SNAKE_CASE`` names. Real files of 2025-09-01, 2026-12-04
and 2026-12-07 carry exactly these 15 columns, none undocumented.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_CONSOLIDATED_TRADES = FileContract(
    "Consolidated Trades",
    "bdi_consolidated_trades",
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
