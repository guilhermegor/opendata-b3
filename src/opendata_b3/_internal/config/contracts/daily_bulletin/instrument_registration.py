"""Data contract — BDI instrument registration (``InstrumentRegistration``).

The registration data of the over-the-counter fixed-income instruments (*Cadastro de
instrumentos de balcão*) published in the Boletim Diário do Mercado: one row per instrument and
trading session, with its issuer, type, indexer, spread, maturity, issued quantity and unit price
and the way it was offered.

The layout is B3's glossary *Cadastro de instrumentos (Balcão)* (``Glossarios_Cadastro_balcao``,
version of 20/08/2025), compared with **live** ``InstrumentRegistration`` responses (sessions
2026-11-09 to 2026-12-07). Both name 18 fields in the same order and with the same meaning. Column
names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI base; the
source's own spellings ``Effort`` (*Esforço restrito*) and ``Offert`` (*Indicador oferta*) are
kept, so ``EFFORT`` and ``OFFERT`` trace straight back to the payload.

The first column, ``DT_REF`` (``DtRef``), is the trading session; the API marks it hidden in its
own table, but it arrives in every row.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the issuer is a name, not a CNPJ.
BDI_INSTRUMENT_REGISTRATION = FileContract(
    "BDI Instrument Registration",
    "bdi_instrument_registration",
    (
        "DT_REF",
        "TCKR_SYMB",
        "ISIN",
        "ISSUER",
        "INSTRUMENT_TYPE",
        "ENCOURAGED",
        "SERIAL_NUMBER",
        "ISSUE_NUMBER",
        "INDEXER",
        "INDEXER_PERCENTAGE",
        "ADDITIONAL_FEE",
        "CALCULATION_BASIS",
        "MATURITY",
        "QUANTITY_ISSUED",
        "UNIT_PRICE",
        "EFFORT",
        "ISSUE_TYPE",
        "OFFERT",
    ),
    (),
    bool_full_column=True,
)
