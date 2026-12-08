"""Data contract — primitive risk factors (``FP{yymmdd}.zip``, ``FatoresPrimitivosRisco.txt``).

Source of truth: B3's ``FatoresPrimitivosdeRisco-Atualizado2.xlsx`` (sheet ``FPR``, undated),
confirmed against a real ``FP261204`` file (3,642 body records). The file is headerless: a
header record ``01;dd/mm/aaaa`` followed by body records ``02;…`` with ten fields.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), ``FPR_ID``, ``FPR_NM``, ``VAR_FRMT`` (1 percentual, 2 basis points),
``FPR_GRP_ID``, ``INDCTR_CHMBR_ID`` (fixed ``BVMF``), ``INDCTR_INSTRM_ID``,
``INDCTR_INSTRM_ORIGIN`` (4 ISIN, 8 symbol, H clearinghouse), ``BASE``, ``INTRPLTN_BASE``
(252 or 360) and ``CAPTLZTN_CRIT`` (0 exponential, 1 linear, 2 price).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


PRIMITIVE_RISK_FACTORS = FileContract(
    "Pesquisa por Pregão Primitive Risk Factors",
    "primitive_risk_factors",
    (
        "DT_REF",
        "RCRD_TP",
        "FPR_ID",
        "FPR_NM",
        "VAR_FRMT",
        "FPR_GRP_ID",
        "INDCTR_CHMBR_ID",
        "INDCTR_INSTRM_ID",
        "INDCTR_INSTRM_ORIGIN",
        "BASE",
        "INTRPLTN_BASE",
        "CAPTLZTN_CRIT",
    ),
    (),
    bool_full_column=True,
)
