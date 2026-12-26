"""Data contract — BDI repurchase dealings (``RepurchaseDealings``).

The consolidated *negociações compromissadas* of fixed-income instruments registered on B3's
NoMe platform, published in the Boletim Diário do Pregão: one row per reference date and
instrument type (CCB, CDCA, CPR, CRA, CRI, DEB, LCA, LCI, LF, NC), with the average term in days,
the average financial value, the number of dealings and the total financial value.

Layout document: glossary *Negociações compromissadas (Balcão)*, 15/12/2025 (version 1, the
initial one). Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE``
by the BDI base, and were confirmed against a **live** response (sessions 2025-12-12 to
2026-11-11, 1 701 rows).

The source sends the glossary's six columns, in the glossary's order: ``RPT_DT`` (*Data
referência*), ``TCKR_SYMB`` (*Instrumento financeiro* — it holds the instrument type code, not a
ticker), ``AVERAGE_TERM`` (*Prazo médio*), ``AVERAGE_FINANCIAL`` (*Financeiro médio*),
``NUMBER_OF_DEALINGS`` (*Número de negociações*) and ``FINANCIAL_VALUE`` (*Volume financeiro*).
No column is null on any of the 1 701 rows.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the rows are aggregated by
# instrument type, not by legal entity.
BDI_REPURCHASE_DEALINGS = FileContract(
    "BDI Repurchase Dealings",
    "bdi_repurchase_dealings",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "AVERAGE_TERM",
        "AVERAGE_FINANCIAL",
        "NUMBER_OF_DEALINGS",
        "FINANCIAL_VALUE",
    ),
    (),
    bool_full_column=True,
)
