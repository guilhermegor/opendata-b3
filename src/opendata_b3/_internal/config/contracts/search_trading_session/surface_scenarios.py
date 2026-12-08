"""Data contract — surface scenarios (``CenariosTipoSuperficie{yymmdd}.zip`` members).

Source of truth: B3's ``CenariosdoTipoSuperficie-Atualizado2.xlsx``, confirmed against the
members of the 2026-12-07 file. Each member ``SCENARIO_SURFACE_P0000_FPR_<id>.txt`` is headerless:
a header record ``01;dd/mm/aaaa`` followed by body records ``02;…`` with ten fields (the record
type and nine data fields) and decimal commas.

B3 publishes Portuguese labels only, so each column translates its label: ``DT_REF`` (Data of the
header record, broadcast to every row), ``RCRD_TP`` (Tipo, fixed ``02``), ``FPR_ID`` (ID do FPR),
``SCNR_ID`` (ID do Cenário), ``SCNR_TP`` (Tipo do Cenário), ``HLDNG_PRD_DAY`` (Dia do Holding
Period; ``0`` is the day's surface, ``1`` to ``10`` the stress days), ``DELTA_STRK_PRC``
(Delta/Preço de Exercício), ``VRTX_CLNDR_DAYS`` (Dias Corridos do Vértice), ``VRTX_WTHDRWL_DAYS``
(Dias de Saque do Vértice; read as business days, which B3 does not state), ``PHI1_VAL`` (Valor em
Phi1) and ``PHI2_VAL`` (Valor em Phi2).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


SURFACE_SCENARIOS = FileContract(
    "Pesquisa por Pregão Surface Scenarios",
    "surface_scenarios",
    (
        "DT_REF",
        "RCRD_TP",
        "FPR_ID",
        "SCNR_ID",
        "SCNR_TP",
        "HLDNG_PRD_DAY",
        "DELTA_STRK_PRC",
        "VRTX_CLNDR_DAYS",
        "VRTX_WTHDRWL_DAYS",
        "PHI1_VAL",
        "PHI2_VAL",
    ),
    (),
    bool_full_column=True,
)
