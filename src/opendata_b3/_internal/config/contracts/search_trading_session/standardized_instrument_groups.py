"""Data contract — standardized instrument groups (``AI{yymmdd}.zip``).

Source of truth: B3's ``AgrupamentodeInstrumentosPadronizados-Atualizado2.xlsx``
(sheet ``AGRUP INSTRUMENTOS PADRONIZADOS``),
confirmed against real ``AI`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DATA`` (the header record's date, broadcast to every row):
``TIPO`` (fixed ``02``), the instrument group, then the instrument's clearinghouse
(``BVMF``), id and origin.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


STANDARDIZED_INSTRUMENT_GROUPS = FileContract(
    "Pesquisa por Pregão Standardized Instrument Groups",
    "standardized_instrument_groups",
    (
        "DATA",
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "IDENTIFICACAO_DA_CAMARA",
        "IDENTIFICACAO_DO_INSTRUMENTO",
        "ORIGEM_DO_INSTRUMENTO",
    ),
    (),
    bool_full_column=True,
)
