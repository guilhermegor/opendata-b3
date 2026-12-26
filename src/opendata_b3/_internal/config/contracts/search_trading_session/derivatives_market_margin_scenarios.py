"""Data contract — margin scenarios for liquid assets (``CN{yymmdd}.zip``, ``CENLIQWEB.txt``).

Source of truth: B3's ``CenariosdeMargemparaAtivosLiquidos-Atualizado.xlsx`` (sheet
``CENÁRIOS MARGEM ATIVOS LIQUIDOS``; glossary PDF v1.1, 05/10/2023), confirmed against a real
``CN261207`` file (136,458 body records). The file is headerless: a 3-field header record
``01;aaaammdd;CENLIQWEB.TXT`` followed by 9-field ``02`` records.

Columns after ``DT_REF`` (the header date): ``RCRD_TP`` (fixed ``02``), ``FPR_NM`` (15 characters,
space padded in the file, stripped here), ``VRTX_CD``, ``SCNRO_ID`` (9998 neutral, 9999 up, 10000
down), ``VAL`` (layout 17.4: signed 17-digit integer, four decimals), ``SCNRO_FACTR``,
``SCNRO_SHOCK_POS``, ``SCNRO_SHOCK_NEG`` (all fixed at zero by the layout) and ``SHOCK_TP``
(``A`` additive, ``M`` multiplicative).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_MARGIN_SCENARIOS = FileContract(
    "Pesquisa por Pregão Derivatives Market Margin Scenarios",
    "derivatives_market_margin_scenarios",
    (
        "DT_REF",
        "RCRD_TP",
        "FPR_NM",
        "VRTX_CD",
        "SCNRO_ID",
        "VAL",
        "SCNRO_FACTR",
        "SCNRO_SHOCK_POS",
        "SCNRO_SHOCK_NEG",
        "SHOCK_TP",
    ),
    (),
    bool_full_column=True,
)
