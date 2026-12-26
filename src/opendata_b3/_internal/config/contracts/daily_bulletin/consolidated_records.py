"""Data contract — BDI consolidated trades (``ConsolidatedRecords``, *Negociação consolidada*).

The end-of-session consolidation of B3's over-the-counter fixed-income trades published in the
Boletim Diário do Pregão: one row per instrument, settlement date and trade classification
(intragroup / extragroup), with quantity, prices and financial volume.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base, so ``TckrSymb`` is declared here as ``TCKR_SYMB``.

Column names are confirmed against a **live** ``ConsolidatedRecords`` response and B3's official
*Negociação consolidada (Balcão)* glossary (15/12/2025). The glossary lists 16 terms; the source
sends those 16 plus ``RPT_DT``, a hidden report date, so 17 columns.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in the
source's order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read;
a column B3 adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the issuer is a free-text name.
BDI_CONSOLIDATED_RECORDS = FileContract(
    "BDI Consolidated Records",
    "bdi_consolidated_records",
    (
        "RPT_DT",
        "TRADE_DATE",
        "TCKR_SYMB",
        "INSTRUMENT_CODE",
        "ISIN",
        "ISSUER",
        "SETTLEMENT_DT",
        "QUANTITY",
        "MINIMUM",
        "AVERAGE",
        "MAXIMUM",
        "CLOSING",
        "REFERENCE_PRICE",
        "NUMBER_OF_TRADES",
        "VOLUME",
        "BUSINESS_CLASS",
        "OSC",
    ),
    (),
    bool_full_column=True,
)
