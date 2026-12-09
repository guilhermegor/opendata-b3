"""Data contract — options settlement calendar (B3 institutional page).

Page: *Calendário de vencimentos de opções sobre ações e índices*, under the PUMA trading system.
B3 publishes no layout document; the page's own table header is the contract: ``Mês``, ``Dia`` and
``Detalhe``, captured live on 2026-12-08 (two year tabs, 2026 and 2027). Names are the header
labels in UPPER_SNAKE. A **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


OPTIONS_SETTLEMENT_CALENDAR = FileContract(
    "Options settlement calendar",
    "options_settlement_calendar",
    ("MES", "DIA", "DETALHE"),
    (),
    bool_full_column=True,
)
