"""Data contract — BDI OTC registration without CCP (``OTCRegistrationWCCP``).

The *Derivativos de balcão, registro sem CCP* table of the Boletim Diário do Mercado. Layout:
Derivativos de Balcão (BDI),
checked against **live** ``OTCRegistrationWCCP`` responses (queried 2026-12-08); where the document
names no columns, the names and PT labels come from the API's own table metadata.

Column names are the API's field names converted to ``UPPER_SNAKE_CASE`` by the BDI base.

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column
B3 adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column.
BDI_OTC_REGISTRATION_WCCP = FileContract(
    "BDI Otc Registration Without Ccp",
    "bdi_otc_registration_wccp",
    (
        "TCKR_SYMB",
        "TRAD_QTY",
        "FINANCIAL_VOL",
    ),
    (),
    bool_full_column=True,
)
