"""Data contract — spot scenarios (``CenariosTipoSpot{yymmdd}.zip`` members).

Source of truth: B3's ``CenariosdoTipoSpot-Atualizado2.xlsx`` (page "Layout dos arquivos" of
Pesquisa por Pregão), confirmed against members of the 2026-12-22 and 2026-12-23 files. Each member
``SCENARIO_SPOT_P0000_FPR_<id>.txt`` is headerless: a header record ``01;dd/mm/aaaa`` followed by
body records ``02;…`` with seven fields and decimal commas. The ZIP also holds
``SCENARIO_PRICE_P0000_FPR_<id>.txt`` members with the same records, which the layout does not
mention.

B3 publishes Portuguese labels only, so each column is the upper-snake form of its label, accents
stripped, never translated or abbreviated. Every column has a label in the layout, so none is
inferred (``INFERIDO_``).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


SPOT_SCENARIOS = FileContract(
    "Pesquisa por Pregão Spot Scenarios",
    "spot_scenarios",
    (
        "DATA",
        "TIPO",
        "ID_DO_FPR",
        "ID_DO_CENARIO",
        "TIPO_DO_CENARIO",
        "DIA_DO_HOLDING_PERIOD",
        "VALOR_EM_PHI1",
        "VALOR_EM_PHI2",
    ),
    (),
    bool_full_column=True,
)
