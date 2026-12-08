"""Data contract — instrument group parameters (``PG{yymmdd}.zip``).

Source of truth: B3's ``ParametrosdeGruposdeInstrumentos-Atualizado.xlsx``
(sheet ``PARÂMETROS GRUPOS DE INSTRUMENT``),
confirmed against real ``PG`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), the group, market, classification, the holding period, the
liquidity limit, the sub-portfolio, settlement and settlement-at-maturity terms, the
maturity interval bounds and the generic-model indicator.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


INSTRUMENT_GROUP_PARAMETERS = FileContract(
    "Pesquisa por Pregão Instrument Group Parameters",
    "instrument_group_parameters",
    (
        "DT_REF",
        "RCRD_TP",
        "INSTRM_GRP_ID",
        "MKT_CD",
        "CLSSFCTN_NM",
        "MIN_CLSNG_TERM",
        "LIQDTY_LIMIT",
        "SUBPRTFL_TERM",
        "STLMT_TERM",
        "STLMT_TERM_AT_MATRTY",
        "MATRTY_INTRVL_START_DT",
        "MATRTY_INTRVL_END_DT",
        "GENRC_MODEL_INDCTR",
    ),
    (),
    bool_full_column=True,
)
