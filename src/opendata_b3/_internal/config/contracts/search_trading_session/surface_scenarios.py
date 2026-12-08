"""Data contract — surface scenarios (``CenariosTipoSuperficie{yymmdd}.zip`` members).

Source of truth: B3's ``CenariosdoTipoSuperficie-Atualizado2.xlsx``, confirmed against the
members of the 2026-12-07 file. Each member ``SCENARIO_SURFACE_P0000_FPR_<id>.txt`` is headerless:
a header record ``01;dd/mm/aaaa`` followed by body records ``02;…`` with ten fields (the record
type and nine data fields) and decimal commas.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), ``FPR_ID``, ``SCNR_ID``, ``SCNR_TP``, ``HLDNG_PRD_DAYS`` (holding
period; ``0`` is the day's surface, ``1`` to ``10`` the stress days), ``DELTA_STRK`` (delta or
strike of the surface point), ``CLNDR_DAYS``, ``BUS_DAYS`` (the vertex, in calendar and business
days), ``PHI1`` and ``PHI2``.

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
        "HLDNG_PRD_DAYS",
        "DELTA_STRK",
        "CLNDR_DAYS",
        "BUS_DAYS",
        "PHI1",
        "PHI2",
    ),
    (),
    bool_full_column=True,
)
