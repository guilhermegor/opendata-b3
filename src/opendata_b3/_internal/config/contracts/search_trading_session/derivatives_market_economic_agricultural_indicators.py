"""Data contract — derivatives market, economic and agricultural indicators (``ID{yymmdd}.ex_``).

Pinned to B3's layout document ``Indica.xls`` ("Layout Mercado de Derivativos - Indicadores
Econômicos e Agropecuários", versions Parcial and Final, identical sheets): a fixed-width text
file of 109 characters per record, headerless. Column names are B3's own field labels in
Portuguese, in ``UPPER_SNAKE`` without accents.

The 9 fields of the document become 8 columns: the ``Filler`` (positions 74-109) is not emitted.
The ``Valor do indicador na data`` field (positions 47-71) carries a leading ``+``/``-`` sign in
its first character and 24 digits; the sign is folded into ``VALOR_DO_INDICADOR_NA_DATA`` and the
value is the digits divided by ``10 ** NUMERO_DE_DECIMAIS_DO_VALOR`` (the count varies per record,
``00`` to ``11``), as an exact ``Decimal``.

A real ``ID261207`` (5,133 records, two session dates) matched the document on every width and
position. Divergence: the document's "Tabela 1" lists six groups (``IA DE RT BV ME ID``) but the
file carries 29 (``RT`` holds 4,986 of the records); ``GRUPO_DO_INDICADOR`` is therefore free text.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_ECONOMIC_AGRICULTURAL_INDICATORS = FileContract(
    "Derivatives Market Economic Agricultural Indicators",
    "derivatives_market_economic_agricultural_indicators",
    (
        "IDENTIFICACAO_DA_TRANSACAO",
        "COMPLEMENTO_DA_TRANSACAO",
        "TIPO_DE_REGISTRO",
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "GRUPO_DO_INDICADOR",
        "CODIGO_DO_INDICADOR",
        "VALOR_DO_INDICADOR_NA_DATA",
        "NUMERO_DE_DECIMAIS_DO_VALOR",
    ),
    (),
    bool_full_column=True,
)
