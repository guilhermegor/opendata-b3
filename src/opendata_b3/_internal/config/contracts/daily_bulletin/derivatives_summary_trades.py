"""Data contract — BDI derivatives operations summary (``DerivativesOperation2``).

The day's derivatives trading summary in the Boletim Diário do Pregão: one row per contract line
(for example *BGI: BOI GORDO - FUTURO*) and per subtotal or grand-total line, with the number of
trades, the contracts traded and the total volume in BRL and USD.

Layout: **inferred from the live payload** (session 2026-12-10); B3 publishes no glossary for this
table. Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the
BDI base. The payload's own column labels (``friendlyNamePt``) are *TckrSymb*, *Categoria*,
*Mercado*, *Commodity* (on ``Derivatives``), *Tipo de contrato*, *Número de negócios*,
*Contratos negociados*, *Volume total (R$)*, *Volume total (US$)* and *Ordem*; the field names are
kept as the source sends them.

The source sends ten named columns, and each row carries an eleventh, unnamed value that is
``null`` on every row; the base trims it. Subtotal and total rows reuse the same columns, with
empty ``TCKR_SYMB``, ``DERIVATIVES`` and ``TIPO``; ``ORDER_COL`` is the unique row position.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: this dataset keys on contract lines.
BDI_DERIVATIVES_SUMMARY_TRADES = FileContract(
    "BDI Derivatives Summary Trades",
    "bdi_derivatives_summary_trades",
    (
        "TCKR_SYMB",
        "CATEGORY",
        "MARKET",
        "DERIVATIVES",
        "TIPO",
        "NMBR_TRADES_DAY",
        "NMBR_CNTRCTS_DAY",
        "TOTAL_VLM_RS",
        "TOTAL_VLM_US",
        "ORDER_COL",
    ),
    (),
    bool_full_column=True,
)
