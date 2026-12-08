"""Data contract — risk formulas (``FR{yymmdd}.zip``).

Source of truth: B3's ``FormulasdeRisco-Atualizado2.xlsx``
(sheet ``FÓRMULAS DE RISCO``),
confirmed against real ``FR`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), ``RISK_FRMLA_ID`` and ``RISK_FRMLA_NM``.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


RISK_FORMULAS = FileContract(
    "Pesquisa por Pregão Risk Formulas",
    "risk_formulas",
    (
        "DT_REF",
        "RCRD_TP",
        "RISK_FRMLA_ID",
        "RISK_FRMLA_NM",
    ),
    (),
    bool_full_column=True,
)
