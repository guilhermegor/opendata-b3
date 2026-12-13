"""Data contracts — the tariff files ``DI`` (BVBG.044.01), ``UN`` (043.01) and ``VA`` (024.01).

Layouts: B3's BVBG taxonomy workbooks *Custo Unitário Diário de Tarifação* (``BVBG.044``),
*Custo Unitário de Tarifação* (``BVBG.043``) and *Informações Variáveis de Tarifação*
(``BVBG.024``), checked against real ``DI261207`` (34,945 records), ``UN261201`` (304) and
``VA261201`` (134). Each is a **subset** contract (``bool_full_column=False``): it requires the
report date, the instrument-group keys and, for ``DI`` / ``UN``, the application period and
unit-cost fields listed below; other fields flow through as typed columns.

``DI`` / ``UN`` also carry ``STRTGY_LEG_CD``, present in the live files but absent from the
layout. ``UN`` carries the rollover block (``RLVR_*``).
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


FEE_DAILY_UNIT_COST = FileContract(
    "Pesquisa por Pregão Fee Daily Unit Cost",
    "fee_daily_unit_cost",
    (
        "RPT_DT",
        "INITL_APPL_DT",
        "FNL_APPL_DT",
        "SGMT",
        "MKT",
        "ASST",
        "DAY_TRAD_IND",
        "TRAD_TX_TP",
        "XCHG_FEE_UNIT_COST",
        "REGN_FEE_UNIT_COST",
    ),
    (),
)
FEE_UNIT_COST = FileContract(
    "Pesquisa por Pregão Fee Unit Cost",
    "fee_unit_cost",
    FEE_DAILY_UNIT_COST.tuple_required,
    (),
)
VARIABLE_FEES = FileContract(
    "Pesquisa por Pregão Variable Fees",
    "variable_fees",
    ("RPT_DT", "VLDTY_FR_DT_TM", "VLDTY_TO_DT_TM", "SGMT", "MKT", "ASST"),
    (),
)
