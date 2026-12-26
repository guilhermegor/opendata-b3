"""Data contract — BDI securities lending contract renewals (``Renewals``).

The renewals of securities-lending contracts (*renovações de empréstimos*, "BTB") published in the
Boletim Diário do Pregão: one row per renewal, with the instrument, the contract quantity and
financial value, the remuneration rate, the trade number and the lender and borrower participants.

Layout: **layout inferido do payload ao vivo** (session 2026-12-04, 23 386 rows in 24 pages). B3
publishes no glossary for this table. Column names are the API's PascalCase field names converted
to ``UPPER_SNAKE_CASE`` by the BDI base; none was invented.

The source sends 15 columns: ``DT_REF`` (session), ``TCKR_SYMB``, ``ASSET_OBJECT_ISIN``,
``BTBCONTRACT_QUANTITY``, ``BTBCONTRACT_FINANCIAL_VALUE``, ``REMUNERATION_RATE_PERCENT``,
``TRADE_NUMBER``, ``MARKET_TYPE``, ``RENEWAL_TYPE``, the lender and borrower participant code and
name, and the two group headers ``BORROWER`` / ``LENDER``. The group headers are the borrower and
lender column groups of B3's table: they carry no data and are ``null`` on every row.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: participants are identified by
# B3 participant code and name, not by a legal-entity number.
BDI_BTB_RENEWALS = FileContract(
    "BDI BTB Renewals",
    "bdi_btb_renewals",
    (
        "DT_REF",
        "TCKR_SYMB",
        "ASSET_OBJECT_ISIN",
        "BTBCONTRACT_QUANTITY",
        "BTBCONTRACT_FINANCIAL_VALUE",
        "REMUNERATION_RATE_PERCENT",
        "TRADE_NUMBER",
        "MARKET_TYPE",
        "RENEWAL_TYPE",
        "LENDER_PARTICIPANT_CODE",
        "LENDER_PARTICIPANT_NAME",
        "BORROWER_PARTICIPANT_CODE",
        "BORROWER_PARTICIPANT_NAME",
        "BORROWER",
        "LENDER",
    ),
    (),
    bool_full_column=True,
)
