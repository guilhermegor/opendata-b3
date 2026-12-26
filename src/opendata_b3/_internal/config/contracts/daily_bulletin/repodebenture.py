"""Data contract — BDI debenture repurchase trades (``Repodebenture``).

The daily record of *Debêntures negociações compromissadas* published in the Boletim Diário do
Pregão: repurchase (repo) trades in debentures registered on B3's NoMe platform, one row per
instrument and commitment date, with the number of trades, the quantity traded, the term in days
and the financial value.

Layout document: glossary *Debêntures negociações compromissadas (Balcão)*, 15/12/2025
(``Glossario_Debentures_Negociacoes_Compromissadas_Balcao.pdf``). Column names are the API's
PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI base, and were confirmed
against a **live** response (sessions 2026-12-01, 03 and 04).

The source sends seven columns, in the glossary's order: ``RPT_DT`` (reference date),
``TCKR_SYMB`` (the glossary's *Código IF*), ``NUMBER_OF_DEALINGS``, ``QUANTITY_TRADED``,
``COMMITMENT_DATE``, ``TERM`` and ``FINANCIAL_VALUE``. No column is null on any row.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on debenture
# tickers, not legal entities.
BDI_REPODEBENTURE = FileContract(
    "BDI Repodebenture",
    "bdi_repodebenture",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "NUMBER_OF_DEALINGS",
        "QUANTITY_TRADED",
        "COMMITMENT_DATE",
        "TERM",
        "FINANCIAL_VALUE",
    ),
    (),
    bool_full_column=True,
)
