"""Data contract — primitive risk factors (``FP{yymmdd}.zip``, ``FatoresPrimitivosRisco.txt``).

Source of truth: B3's ``FatoresPrimitivosdeRisco-Atualizado2.xlsx`` (sheet ``FPR``, undated),
confirmed against a real ``FP261204`` file (3,642 body records). The file is headerless: a
header record ``01;dd/mm/aaaa`` followed by body records ``02;…`` with ten fields.

Columns, in file order, after ``DATA`` (the header record's date, broadcast to every row):
``TIPO`` (fixed ``02``), ``ID_DO_FPR``, ``NOME_DO_FPR``, ``FORMATO_DE_VARIACAO`` (1 percentual, 2
basis points), ``ID_DO_GRUPO_DE_FPR``, ``IDENTIFICACAO_DA_CAMARA_DO_INDICADOR`` (fixed ``BVMF``),
``IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR``, ``ORIGEM_DO_INSTRUMENTO_DO_INDICADO`` (4 ISIN, 8
symbol, H clearinghouse), ``BASE``, ``BASE_DE_INTERPOLACAO`` (252 or 360) and
``CRITERIO_DE_CAPITALIZACAO`` (0 exponential, 1 linear, 2 price).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


PRIMITIVE_RISK_FACTORS = FileContract(
    "Pesquisa por Pregão Primitive Risk Factors",
    "primitive_risk_factors",
    (
        "DATA",
        "TIPO",
        "ID_DO_FPR",
        "NOME_DO_FPR",
        "FORMATO_DE_VARIACAO",
        "ID_DO_GRUPO_DE_FPR",
        "IDENTIFICACAO_DA_CAMARA_DO_INDICADOR",
        "IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR",
        "ORIGEM_DO_INSTRUMENTO_DO_INDICADO",
        "BASE",
        "BASE_DE_INTERPOLACAO",
        "CRITERIO_DE_CAPITALIZACAO",
    ),
    (),
    bool_full_column=True,
)
