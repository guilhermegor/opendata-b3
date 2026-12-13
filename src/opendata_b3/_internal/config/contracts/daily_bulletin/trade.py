"""Data contract — BDI trade by trade of over-the-counter fixed income (``Trade``).

The *Negócio a negócio (Balcão)* table of the Boletim Diário do Mercado: one row per registered
trade, with quantity, price, volume, rate, origin, time and situation.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base; no rename is needed (``TckrSymb`` is the glossary's *Código IF*, a real instrument code).

The layout is B3's glossary *Negócio a negócio (Balcão)*
(``Glossario_Negocios_a_Negocio_balcao``, 18/03/2026, 14 fields), checked against **live**
responses (2026-12-07). The source adds ``RPT_DT``, a hidden ``DT_REF`` and ``ID_SER``, which the
glossary does not name.

This is a **full-column** contract: ``tuple_required`` pins the complete header, in order.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the issuer is a free-text name.
BDI_TRADE = FileContract(
    "BDI Trade",
    "bdi_trade",
    (
        "RPT_DT",
        "DT_REF",
        "INSTRUMENT_TYPE",
        "ISSUER",
        "TCKR_SYMB",
        "QUANTITY",
        "PRICE",
        "VOL",
        "RATE",
        "ORIGIN",
        "TRADE_TIME",
        "TRADE_DATE",
        "TRADE_CODE",
        "ISIN",
        "SETTLEMENT_DT",
        "SITUATION",
        "ID_SER",
    ),
    (),
    bool_full_column=True,
)
