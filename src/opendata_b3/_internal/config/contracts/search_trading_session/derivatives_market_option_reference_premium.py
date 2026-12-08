"""Data contract — B3 derivatives market, option reference premium (``PE{yymmdd}.ex_``).

Names come from B3's layout document ``Premio.xls`` ("Layout Mercado de Derivativos - Prêmio de
Referência para Opções", PS/PR/D105/0199), in its own Portuguese labels. The live file does **not**
follow that document's 68-character fixed-width layout: a real ``PE261204`` (63,678 options) is a
``;``-delimited text with the reference date alone on the first line and seven fields per option.
Six of them are fields of the document (the series now holds the full option ticker); the seventh
has no label anywhere in B3's material and is named ``INFERIDO_VOLATILIDADE``. The reference date,
which the document gives as a per-record field, is carried from the first line.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_OPTION_REFERENCE_PREMIUM = FileContract(
    "Derivatives Market Option Reference Premium",
    "derivatives_market_option_reference_premium",
    (
        "DATA_REFERENCIA",
        "SERIE_OPCOES",
        "INDICADOR_TIPO_OPCAO",
        "TIPO_OPCAO",
        "DATA_VENCIMENTO_CONTRATO",
        "PRECO_EXERCICIO_OPCOES",
        "PRECO_REFERENCIA_OPCAO",
        "INFERIDO_VOLATILIDADE",
    ),
    (),
    bool_full_column=True,
)
