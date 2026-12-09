"""Data contract — surface scenarios (``CenariosTipoSuperficie{yymmdd}.zip`` members).

Source of truth: B3's ``CenariosdoTipoSuperficie-Atualizado2.xlsx``, confirmed against the
members of the 2026-12-07 file. Each member ``SCENARIO_SURFACE_P0000_FPR_<id>.txt`` is headerless:
a header record ``01;dd/mm/aaaa`` followed by body records ``02;…`` with ten fields (the record
type and nine data fields) and decimal commas.

B3 publishes Portuguese labels only, so each column is the upper-snake form of its label, accents
stripped, never translated or abbreviated: ``DATA`` (Data of the header record, broadcast to every
row), ``TIPO`` (fixed ``02``), ``ID_DO_FPR``, ``ID_DO_CENARIO``, ``TIPO_DO_CENARIO``,
``DIA_DO_HOLDING_PERIOD`` (``0`` is the day's surface, ``1`` to ``10`` the stress days),
``DELTA_PRECO_DE_EXERCICIO``, ``DIAS_CORRIDOS_DO_VERTICE``, ``DIAS_DE_SAQUE_DO_VERTICE`` (read as
business days, which B3 does not state), ``VALOR_EM_PHI1`` and ``VALOR_EM_PHI2``. Every column
has a label in the layout, so none is inferred (``INFERIDO_``).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


SURFACE_SCENARIOS = FileContract(
    "Pesquisa por Pregão Surface Scenarios",
    "surface_scenarios",
    (
        "DATA",
        "TIPO",
        "ID_DO_FPR",
        "ID_DO_CENARIO",
        "TIPO_DO_CENARIO",
        "DIA_DO_HOLDING_PERIOD",
        "DELTA_PRECO_DE_EXERCICIO",
        "DIAS_CORRIDOS_DO_VERTICE",
        "DIAS_DE_SAQUE_DO_VERTICE",
        "VALOR_EM_PHI1",
        "VALOR_EM_PHI2",
    ),
    (),
    bool_full_column=True,
)
