"""Data contract — BDI DI over rates (``DIover``).

The overnight interbank deposit (*Depósito Interfinanceiro*, DI) rate published in the Boletim
Diário do Mercado: one row per trading session, with the number of operations, the financial
volume, the average rate, the daily capitalisation factor and the SELIC rate for that day.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base, except ``NMBR_OPS``: the API publishes the number of operations under the field code
``TckrSymb``, which the reader renames (see :class:`BdiDiOverReader`).

The layout is B3's glossary *Taxas DI Over* (``Glossario_Taxas_DI_Over_balcao_4``, version of
15/12/2025, revised March 2026), confirmed against a **live** ``DIover`` response. Both name six
columns in the same order — *Data referência*, *Número de operações*, *Volume financeiro*,
*Média*, *Fator diário*, *Taxa SELIC* — and the source sends no hidden column.

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column
B3 adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table is a market rate series.
BDI_DI_OVER = FileContract(
    "BDI DI Over",
    "bdi_di_over",
    (
        "RPT_DT",
        "NMBR_OPS",
        "FINANCIAL_VOLUME",
        "AVERAGE",
        "DAILY_FACTOR",
        "SELIC_RATE",
    ),
    (),
    bool_full_column=True,
)
