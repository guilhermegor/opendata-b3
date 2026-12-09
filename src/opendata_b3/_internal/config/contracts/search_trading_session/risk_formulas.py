"""Data contract — risk formulas (``FR{yymmdd}.zip``).

Source of truth: B3's ``FormulasdeRisco-Atualizado2.xlsx``
(sheet ``FÓRMULAS DE RISCO``),
confirmed against real ``FR`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DATA`` (the header record's date, broadcast to every row):
``TIPO`` (fixed ``02``), ``ID_DA_FORMULA_DE_RISCO`` and ``NOME_DA_FORMULA_DE_RISCO``.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


RISK_FORMULAS = FileContract(
    "Pesquisa por Pregão Risk Formulas",
    "risk_formulas",
    (
        "DATA",
        "TIPO",
        "ID_DA_FORMULA_DE_RISCO",
        "NOME_DA_FORMULA_DE_RISCO",
    ),
    (),
    bool_full_column=True,
)
