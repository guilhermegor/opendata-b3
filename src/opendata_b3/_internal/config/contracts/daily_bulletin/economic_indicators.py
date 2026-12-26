"""Data contract — BDI economic indicators (``EconomicIndicators``).

The market indicators B3 uses to price futures and options contracts, published in the Boletim
Diário do Mercado (*Indicadores e informativos*): one row per contract asset and indicator, with
the asset's description, its segment, the indicator's symbol and description, and its value.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base, except ``ASST``: the API publishes the asset code under the field name ``TckrSymb``, which
the reader renames (see :class:`BdiEconomicIndicatorsReader`).

The layout is B3's glossary *Indicadores Econômicos (BDI)* (30/11/2023, first version), checked
against **live** ``EconomicIndicators`` responses. The glossary names six columns — *Ativo*,
*Descrição do contrato*, *Segmento*, *Símbolo do indicador*, *Descrição do indicador*, *Valor* —
and the source sends the same six, in the same order, **preceded by a seventh**, *Data*
(``RptDt``), which the glossary does not list (it documents a CSV whose date is in the file name).

This is a **full-column** contract: ``tuple_required`` pins the source's *complete* header, in
order, with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column
B3 adds flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table is a market indicator set.
BDI_ECONOMIC_INDICATORS = FileContract(
    "BDI Economic Indicators",
    "bdi_economic_indicators",
    (
        "RPT_DT",
        "ASST",
        "ASST_DESC",
        "SGMT",
        "INDC_SYMB",
        "INDC_DESC",
        "INDX_VAL",
    ),
    (),
    bool_full_column=True,
)
