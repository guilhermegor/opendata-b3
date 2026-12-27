"""Data contract — BDI fixed income registration (``Register``).

The *Registro de renda fixa* table of the Boletim Diário do Mercado. Layout: Glossário
_Registro (Balcão)_ (30/06/2026),
checked against **live** ``Register`` responses (queried 2026-12-08); where the document
names no columns, the names and PT labels come from the API's own table metadata.

Column names are the API's field names converted to ``UPPER_SNAKE_CASE`` by the BDI base.

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column
B3 adds flows through to the frame, untyped, and nothing reports it.

No CNPJ column.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_REGISTER = FileContract(
    "BDI Fixed Income Registration",
    "bdi_register",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "QUANTITY_INSTRUMENT",
        "REGISTER_VOLUME",
    ),
    (),
    bool_full_column=True,
)
