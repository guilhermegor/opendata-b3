"""Data contract — B3 FX market, traded rates (``CT{yymmdd}``).

Pinned to B3's layout document "Layout Mercado de Câmbio - Taxas Praticadas, Parâmetros de
Abertura e Operações Contratadas" (``Ctaammdd.xls``): 16 fixed-width fields, 139 characters per
record. A live ``CT261207`` (3 records) matched the document on every position. Field 11 is the
document's "Código do cenário" — ``CODIGO_DO_CENARIO`` here.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


FX_MARKET_TRADED_RATES = FileContract(
    "FX Market Traded Rates",
    "fx_market_traded_rates",
    (
        "IDENTIFICACAO_DA_TRANSACAO",
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "DATA_DE_CONTRATACAO_DAS_TAXAS_PRATICADAS",
        "DATA_DE_LIQUIDACAO_DAS_TAXAS_PRATICADAS",
        "TAXA_PRATICADA_MAXIMA",
        "TAXA_PRATICADA_MINIMA",
        "TAXA_PRATICADA_MEDIA",
        "DATA_DE_CONTRATACAO_DOS_PARAMETROS_DE_ABERTURA",
        "DATA_DE_LIQUIDACAO_DOS_PARAMETROS_DE_ABERTURA",
        "TAXA_DE_ABERTURA",
        "CODIGO_DO_CENARIO",
        "DATA_DE_CONTRATACAO_DAS_OPERACOES_CONTRATADAS",
        "DATA_DE_LIQUIDACAO_DAS_OPERACOES_CONTRATADAS",
        "NUMERO_DE_OPERACOES_CONTRATADAS",
        "VALOR_DAS_OPERACOES_CONTRATADAS_EM_US",
        "VALOR_DAS_OPERACOES_CONTRATADAS_EM_R",
    ),
    (),
    bool_full_column=True,
)
