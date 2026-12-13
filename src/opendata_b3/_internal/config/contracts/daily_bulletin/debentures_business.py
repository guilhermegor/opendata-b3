"""Data contract — BDI fixed-income securities traded on Puma (``DebenturesBusiness``).

The *Negócios de VM de renda fixa realizados no Puma (Balcão)* table of the Boletim Diário do
Mercado: per instrument, the price range, offers, quantity, number of trades and volume of the
session.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base; no rename is needed here (``TckrSymb`` is the instrument code, the glossary's *Código IF*).

The layout is B3's glossary (``Negocios de VM de renda fixa realizados no Puma - Balcao``,
17/03/2026), checked against **live** responses (2026-12-07): all 14 fields, in the same order
and with the same names.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the issuer is a free-text name.
BDI_DEBENTURES_BUSINESS = FileContract(
    "BDI Debentures Business",
    "bdi_debentures_business",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "COMPANY",
        "OPENING",
        "MINIMUM",
        "MAXIMUM",
        "AVERAGE",
        "FINAL",
        "CLOS_REF_PRIC",
        "PURCHASE_OFFER",
        "SALE_OFFER",
        "QUANT",
        "NEG",
        "VOLUME",
    ),
    (),
    bool_full_column=True,
)
