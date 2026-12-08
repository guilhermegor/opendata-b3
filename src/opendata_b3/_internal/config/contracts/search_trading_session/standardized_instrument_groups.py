"""Data contract — standardized instrument groups (``AI{yymmdd}.zip``).

Source of truth: B3's ``AgrupamentodeInstrumentosPadronizados-Atualizado2.xlsx``
(sheet ``AGRUP INSTRUMENTOS PADRONIZADOS``),
confirmed against real ``AI`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), the instrument group, then the instrument's clearinghouse
(``BVMF``), id and origin.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


STANDARDIZED_INSTRUMENT_GROUPS = FileContract(
    "Pesquisa por Pregão Standardized Instrument Groups",
    "standardized_instrument_groups",
    (
        "DT_REF",
        "RCRD_TP",
        "INSTRM_GRP_ID",
        "CHMBR_ID",
        "INSTRM_ID",
        "INSTRM_ORIGIN",
    ),
    (),
    bool_full_column=True,
)
