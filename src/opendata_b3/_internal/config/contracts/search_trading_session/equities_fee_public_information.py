"""Data contract — the public equities fee file ``TX{yymmdd}.zip`` (BVBG.072).

B3's layout catalogue (*Catálogo de Mensagens Tarifação* v2.16) sits behind the B3 Clientes login
and was **not** read. The columns come from the tags of the real files (48 months, 2023-01 to
2026-12). The ``INFERRED_*`` names are not in the file: they were matched by code against B3's
public *Nova Tarifação de Equities* presentation (2025-07-01, ``BVBG.072.02`` slide).

A **subset** contract (``bool_full_column=False``): it requires the report date, the validity
period and the fee keys and value; other fields flow through as typed columns.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


EQUITIES_FEE_PUBLIC_INFORMATION = FileContract(
    "Pesquisa por Pregão Equities Fee Public Information",
    "equities_fee_public_information",
    (
        "RPT_DT",
        "VLDTY_FR_DT",
        "VLDTY_TO_DT",
        "FEE_GRP_MKT",
        "DAY_TRAD_IND",
        "FEE_TP",
        "FEE_COST_VAL",
    ),
    (),
)
