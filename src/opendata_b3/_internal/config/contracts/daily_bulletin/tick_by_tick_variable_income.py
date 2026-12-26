"""Data contract — BDI trade by trade, variable income.

Source: B3's glossary *Negócio a negócio - Listados* (``Glossario_NegociosListados_PT.pdf``,
15/05/2023, version 3) plus the twelfth column of the live file, ``TipoDoCanal``, which the
glossary does not list. Names are the header's in UPPER_SNAKE. A **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_TICK_BY_TICK_VARIABLE_INCOME = FileContract(
    "BDI trade by trade, variable income",
    "bdi_tick_by_tick_variable_income",
    (
        "DATA_REFERENCIA",
        "CODIGO_INSTRUMENTO",
        "ACAO_ATUALIZACAO",
        "PRECO_NEGOCIO",
        "QUANTIDADE_NEGOCIADA",
        "HORA_FECHAMENTO",
        "CODIGO_IDENTIFICADOR_NEGOCIO",
        "TIPO_SESSAO_PREGAO",
        "DATA_NEGOCIO",
        "CODIGO_PARTICIPANTE_COMPRADOR",
        "CODIGO_PARTICIPANTE_VENDEDOR",
        "TIPO_DO_CANAL",
    ),
    (),
    bool_full_column=True,
)
