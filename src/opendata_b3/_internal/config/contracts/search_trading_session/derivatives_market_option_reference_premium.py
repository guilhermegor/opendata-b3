"""Data contract — B3 derivatives market, option reference premium (``RE{yymmdd}.ex_``).

Pinned to B3's layout document ``Premio.xls`` ("PS/PR/D105/0199 - Prêmio de Referência das
Opções"): a fixed-width text file of 68 characters per record, 13 fields, names in the document's
own Portuguese labels. A real ``RE261204`` (7,918 records) matched it on width, order and
domains, and no column is entirely null.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_OPTION_REFERENCE_PREMIUM = FileContract(
    "Derivatives Market Option Reference Premium",
    "derivatives_market_option_reference_premium",
    (
        "IDENTIFICACAO_DA_TRANSACAO",
        "COMPLEMENTO_DA_TRANSACAO",
        "TIPO_DE_REGISTRO",
        "DATA_DE_REFERENCIA",
        "CODIGO_DA_MERCADORIA",
        "TIPO_DE_MERCADO",
        "SERIE_OPCOES",
        "INDICADOR_DE_TIPO_DE_OPCAO",
        "TIPO_DE_OPCAO",
        "DATA_DE_VENCIMENTO_DO_CONTRATO",
        "PRECO_DE_EXERCICIO_OPCOES",
        "PRECO_DE_REFERENCIA_DA_OPCAO",
        "NUMERO_DE_CASAS_DECIMAIS",
    ),
    (),
    bool_full_column=True,
)
