"""Data contract — BDI settlement of over-the-counter fixed income (``SaleOff``).

The *Liquidação (Balcão)* table of the Boletim Diário do Mercado: the quantity and financial
volume settled per instrument type, operation type and settlement method.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base; no rename is needed (``TckrSymb`` holds an instrument type and ``RefDt`` the operation
date, kept under the source's own names).

The layout is B3's glossary *Liquidação (Balcão)* (``Glossario_Liquidacao_balcao``, 20/08/2025),
checked against **live** responses (2026-12-07). The glossary names seven fields; the source sends
those plus a hidden second reference date, and orders *Instrumento* before *Data de Operação*.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table is an aggregate.
BDI_SALE_OFF = FileContract(
    "BDI Sale Off",
    "bdi_sale_off",
    (
        "RPT_DT",
        "DT_REF",
        "TCKR_SYMB",
        "REF_DT",
        "OPERATION_TYPE",
        "SETTLEMENT_METHOD",
        "QUANTITY",
        "VOLUME",
    ),
    (),
    bool_full_column=True,
)
