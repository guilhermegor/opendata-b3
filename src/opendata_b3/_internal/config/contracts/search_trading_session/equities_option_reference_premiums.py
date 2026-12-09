"""Data contract — B3 equities market, option reference premiums (``PE{yymmdd}.ex_``).

Pinned to B3's layout document ``Premio-de-Acoes.xlsx`` ("Layout Mercado de Ações - Prêmio de
Referência para Opções de Ações"), in its own Portuguese labels: a header with the generation date
and ``;``-delimited records of seven fields. A real ``PE261204`` (63,678 options) matched it, and
no column is entirely null. The generation date from the header is carried onto every row.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


EQUITIES_OPTION_REFERENCE_PREMIUMS = FileContract(
    "Equities Option Reference Premiums",
    "equities_option_reference_premiums",
    (
        "DATA_GERACAO_ARQUIVO",
        "CODIGO_OPCAO",
        "TIPO_OPCAO",
        "MODELO_OPCAO",
        "DATA_VENCIMENTO",
        "PRECO_EXERCICIO",
        "PREMIO_REFERENCIA",
        "VOLATILIDADE_POR_PRECO_EXERCICIO",
    ),
    (),
    bool_full_column=True,
)
