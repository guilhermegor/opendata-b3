"""Data contract — BDI registered securities lending (``BTBLoanBalance``).

The daily summary of the securities-lending contracts registered or renewed manually at B3
(*empréstimos registrados*, "BTB"), published in the Boletim Diário do Pregão: one row per
instrument and market, with the number of contracts, the quantity of assets lent, the financial
volume and the donor/taker rates (minimum, weighted average, maximum).

Layout document: glossary *Empréstimos de Ativos – Empréstimos Registrados (BDI)*, version 2,
22/02/2024. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by
the BDI base, and were confirmed against a **live** response (session 2026-12-04, 4 757 rows).

The source sends 17 columns: ``RPT_DT`` (hidden report date), ``DT_REF`` (session), ``TCKR_SYMB``,
``ISIN``, ``COMPANY``, ``MARKET``, ``QTY_CTRCTS_DAY``, ``VAL_CTRCTS_DAY``, the six rate columns,
``BRLVALUE`` and the two group headers ``DNR`` / ``TKR``. The two group headers are the donor and
taker column groups of B3's table: they carry no data and are ``null`` on every row.

Source names do not match their meaning, and they are kept as sent: ``QTY_CTRCTS_DAY`` is the
number of contracts, ``VAL_CTRCTS_DAY`` is the quantity of assets (the glossary's *Quantidade de
Ativos*) and ``BRLVALUE`` is the financial volume in BRL.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on ticker
# symbols / ISINs, not legal entities.
BDI_BTB_LOAN_BALANCE = FileContract(
    "BDI BTB Loan Balance",
    "bdi_btb_loan_balance",
    (
        "RPT_DT",
        "DT_REF",
        "TCKR_SYMB",
        "ISIN",
        "COMPANY",
        "MARKET",
        "QTY_CTRCTS_DAY",
        "VAL_CTRCTS_DAY",
        "DNR_MIN_RATE",
        "DNR_AVRG_RATE",
        "DNR_MAX_RATE",
        "TKR_MIN_RATE",
        "TKR_AVRG_RATE",
        "TKR_MAX_RATE",
        "BRLVALUE",
        "DNR",
        "TKR",
    ),
    (),
    bool_full_column=True,
)
