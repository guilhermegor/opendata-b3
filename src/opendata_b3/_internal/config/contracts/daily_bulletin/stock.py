"""Data contract — BDI stock of over-the-counter fixed income (``Stock``).

The *Estoque* table of the Boletim Diário do Mercado: one row per fixed-income instrument type
(CDB, LCA, CRI, …), with the issued, market and deposited quantities, the market and deposited
financial volumes, and the number of instruments in stock on the registry and depositary
platform.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base, except ``INSTRUMENT_TYPE``: the API publishes the instrument type code under the field
code ``TckrSymb`` (see :class:`BdiStockReader`).

The layout is B3's glossary *Estoque (Balcão)* (``Glossario_Estoque_balcao``, dated 13/08/2026),
checked against **live** ``Stock`` responses. The glossary names eight fields, in the order
*Data de referência*, *Instrumento Financeiro*, *Quantidade Emitida*, *Quantidade em Mercado*,
*Quantidade Depositada*, *Volume em Mercado*, *Volume Depositado*, *Número de Instrumentos*;
the source sends those eight plus a hidden second date column, ``DtRef``, that the glossary does
not name.

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column
B3 adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table is an aggregate by type.
BDI_STOCK = FileContract(
    "BDI Stock",
    "bdi_stock",
    (
        "RPT_DT",
        "DT_REF",
        "INSTRUMENT_TYPE",
        "QUANTITY_ISSUED",
        "QUANTITY_MARKET",
        "QUANTITY_DEPOSITED",
        "VOLUME_MARKET",
        "VOLUME_DEPOSITED",
        "QUANTITY_INSTRUMENT",
    ),
    (),
    bool_full_column=True,
)
