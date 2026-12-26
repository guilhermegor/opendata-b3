"""Data contract — BDI equities in custody for the ADR program (``Custody``).

The daily table of shares held in custody for the ADR program, published in the Boletim Diário
do Pregão under *Clearing e depositária*: one row per company and share class.

B3 publishes no layout document for this table; the layout is inferred from the live payload
(session 2026-12-09, 64 rows; 2026-12-04, 65 rows). Column names are the API's PascalCase field
names converted to ``UPPER_SNAKE_CASE`` by the BDI base. ``TCKR_SYMB`` holds the company name
(the table labels it *Empresa*), ``TYPE`` the share class and ``QTY_STOCKS`` the quantity of
shares. The rows carry a fourth position with no column name, always ``null``; the base trims it.

This is a **full-column** contract: a missing column raises ``ContractError`` on read; a column B3
adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key, tuple_required (the full header, in source order),
# tuple_cnpj_cols, bool_full_column. No CNPJ column: rows key on company name and share class.
BDI_CLEARING_ADR_CUSTODY = FileContract(
    "BDI Clearing ADR Custody",
    "bdi_clearing_adr_custody",
    ("TCKR_SYMB", "TYPE", "QTY_STOCKS"),
    (),
    bool_full_column=True,
)
