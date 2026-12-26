"""Data contract — B3 derivatives market, swap market rates (``TS{yymmdd}.ex_``).

Pinned to B3's layout document ``TaxaSwap.xls`` ("Layout Mercado de Derivativos - Taxas de Mercado
para Swaps"): a fixed-width text file of 72 characters per record. The 13 fields of the document
become 12 columns — the sign field (``Sinal da taxa teórica``) is folded into the signed
``TAXA_TEORICA``. A live ``TS261204`` (30,589 records) matched the document on every width,
type and order, and no column is entirely null.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_SWAP_MARKET_RATES = FileContract(
    "Derivatives Market Swap Market Rates",
    "derivatives_market_swap_market_rates",
    (
        "IDENTIFICACAO_DA_TRANSACAO",
        "COMPLEMENTO_DA_TRANSACAO",
        "TIPO_DE_REGISTRO",
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "CODIGO_DAS_CURVAS_A_TERMO",
        "CODIGO_DA_TAXA",
        "DESCRICAO_DA_TAXA",
        "NUMERO_DE_DIAS_CORRIDOS_DA_TAXA_DE_JURO",
        "NUMERO_DE_SAQUES_DA_TAXA_DE_JURO",
        "TAXA_TEORICA",
        "CARACTERISTICA_DO_VERTICE",
        "CODIGO_DO_VERTICE",
    ),
    (),
    bool_full_column=True,
)
