"""Data contract — BDI open positions in listed derivatives (``OpenPositionsEquities``).

The *Posições em aberto* table of the Boletim Diário do Mercado: futures (open interest) and
options on equities (covered, uncovered, blocked, borrowed and lent positions) per instrument.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base. The API sends **no date column**: ``RPT_DT`` is stamped by the reader with the requested
session and placed first, where the glossary has it (see :class:`BdiOpenPositionsEquitiesReader`).

The layout is B3's glossary *Posições em Aberto em Derivativos (Listado)*
(``DerivativesOpenPositionFile``, 05/10/2023, 17 fields), checked against **live** responses
(2026-12-07). Differences are listed on the reader's docs page.

This is a **full-column** contract: ``tuple_required`` pins the complete header, in order.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, RPT_DT first,
# then the source order), tuple_cnpj_cols, bool_full_column.
BDI_OPEN_POSITIONS_EQUITIES = FileContract(
    "BDI Open Positions Equities",
    "bdi_open_positions_equities",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "ISIN",
        "ASST",
        "XPRTN_CD",
        "SGMT_NM",
        "OPN_INTRST",
        "VARTN_OPN_INTRST",
        "DSTRBTN_ID",
        "CVRD_QTY",
        "TTL_BLCKD_POS",
        "UCVRD_QTY",
        "TTL_POS",
        "BRRWR_QTY",
        "LNDR_QTY",
        "CUR_QTY",
        "LOCKED_QTY",
        "UNLOCKED_QTY",
        "FWD_PRIC",
    ),
    (),
    bool_full_column=True,
)
