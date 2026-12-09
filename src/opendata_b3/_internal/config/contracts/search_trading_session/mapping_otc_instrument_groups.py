"""Data contract — mapping otc instrument groups (``MO{yymmdd}.zip``).

Source of truth: B3's ``MapeamentodeGruposdeInstrumentosOTC-Atualizado2.xlsx``
(sheet ``MAPEAMENTO INSTRUMENTOS OTC``),
confirmed against real ``MO`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DATA`` (the header record's date, broadcast to every row):
``TIPO`` (fixed ``02``), the instrument group, the underlying's clearinghouse
(``BVMF``), id and origin, then the risk formula, FPR, qualifier id and qualifier
description.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


MAPPING_OTC_INSTRUMENT_GROUPS = FileContract(
    "Pesquisa por Pregão Mapping OTC Instrument Groups",
    "mapping_otc_instrument_groups",
    (
        "DATA",
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "IDENTIFICACAO_DA_CAMARA_DO_ATIVO_OBJETO",
        "IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO",
        "ORIGEM_DO_INSTRUMENTO_DO_ATIVO_OBJETO",
        "ID_DA_FORMULA_DE_RISCO",
        "ID_DO_FPR",
        "ID_DO_QUALIFICADOR",
        "DESCRICAO_DO_QUALIFICADOR",
    ),
    (),
    bool_full_column=True,
)
