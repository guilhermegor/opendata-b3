"""Data contract — BDI TDA nominal values (``TDA``).

The *TDA - Valores nominais (Balcão)* table of the Boletim Diário do Mercado: the nominal value
of each TDA type. B3 publishes it once a month, on the fifth business day.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base; no rename is needed (``TckrSymb`` holds the TDA type, kept under the source's own name).

The layout is B3's glossary *TDA - Valores nominais (Balcão)*
(``Glossario_TDA_Valores_Nominais_balcao``, 15/12/2025), checked against **live** responses
(2026-12-07): the same three fields, in the same order.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column.
BDI_TDA = FileContract(
    "BDI TDA",
    "bdi_tda",
    ("RPT_DT", "TCKR_SYMB", "NOMINAL_VALUE"),
    (),
    bool_full_column=True,
)
