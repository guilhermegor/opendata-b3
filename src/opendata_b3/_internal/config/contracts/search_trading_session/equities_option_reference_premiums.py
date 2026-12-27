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
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "CODIGO_DA_OPCAO",
        "TIPO_DE_OPCAO",
        "MODELO_DE_OPCAO",
        "DATA_DE_VENCIMENTO",
        "PRECO_DE_EXERCICIO",
        "PREMIO_DE_REFERENCIA",
        "VOLATILIDADE_POR_PRECO_DE_EXERCICIO",
    ),
    (),
    bool_full_column=True,
)
