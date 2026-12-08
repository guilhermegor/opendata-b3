"""Data contract — BDI OTC registration without CCP (``OTCRegistrationWCCP``).

The *Derivativos de balcão, registro sem CCP* table of the Boletim Diário do Mercado. Layout:
Derivativos de Balcão (BDI),
checked against **live** ``OTCRegistrationWCCP`` responses (queried 2026-12-08); where the document
names no columns, the names and PT labels come from the API's own table metadata.

Column names are the API's field names converted to ``UPPER_SNAKE_CASE`` by the BDI base,
except the renamed field (see the reader).

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, and ``bool_full_column=True``, so a B3-*added* column surfaces as drift.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column.
BDI_OTC_REGISTRATION_WCCP = FileContract(
    "BDI Otc Registration Without Ccp",
    "bdi_otc_registration_wccp",
    (
        "INSTRUMENT_TYPE",
        "TRAD_QTY",
        "FINANCIAL_VOL",
    ),
    (),
    bool_full_column=True,
)
