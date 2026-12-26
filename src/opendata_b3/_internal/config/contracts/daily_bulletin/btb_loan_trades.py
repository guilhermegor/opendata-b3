"""Data contract — BDI securities lending trades (``BTBTrade``).

The individual securities-lending trades registered at B3 (*banco de títulos*, "BTB"), published
in the Boletim Diário do Pregão: one row per trade, with the instrument, quantity, remuneration
rate, trade number, market, entry timestamp and the donor/taker participants.

Layout source: **inferred from the live payload** (layout inferido do payload ao vivo). No B3
glossary for this table was found, so the column names are the API's own PascalCase field names
converted to ``UPPER_SNAKE_CASE`` by the BDI base, and their meanings are the ``friendlyNamePt``
and tooltip labels B3 itself sends in the response header (session 2026-12-09, 1 000-row pages).
No column is renamed or prefixed: every one is named by the source.

The source sends 15 named columns — ``TCKR_SYMB``, ``QUANTITY``, ``RATE``, ``TRADE_ID``,
``MARKET_BTB``, ``ENTRY_DATE``, ``ENTRY_TIME``, ``ENTRY_SELLER``, ``ENTRY_SELLER_NM``,
``ENTRY_BUYER``, ``ENTRY_BUYER_NM``, ``UPDATE_ACTION``, ``TRADE_SESSION_ID`` and the two group
headers ``SELLER`` / ``BUYER`` (``isGroup: true``: the donor and taker participant groups of B3's
table, ``null`` on every row). Rows carry one extra unnamed trailing position, always ``null``,
which the BDI base trims.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: participants are identified by B3
# participant codes and names, not legal-entity numbers.
BDI_BTB_LOAN_TRADES = FileContract(
    "BDI BTB Loan Trades",
    "bdi_btb_loan_trades",
    (
        "TCKR_SYMB",
        "QUANTITY",
        "RATE",
        "TRADE_ID",
        "MARKET_BTB",
        "ENTRY_DATE",
        "ENTRY_TIME",
        "ENTRY_SELLER",
        "ENTRY_SELLER_NM",
        "ENTRY_BUYER",
        "ENTRY_BUYER_NM",
        "UPDATE_ACTION",
        "TRADE_SESSION_ID",
        "SELLER",
        "BUYER",
    ),
    (),
    bool_full_column=True,
)
