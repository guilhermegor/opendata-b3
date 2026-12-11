"""Data contract — update time series of the *Pesquisa por pregão* page (B3 institutional page).

Page: *Pesquisa por pregão* (Boletins diários), the listing of downloadable files. B3 publishes no
layout document; the page's own tables are the contract: ``Arquivos - Clearing B3`` / ``Cenários de
risco`` over the columns ``Data`` and ``Atualização``, captured live on 2026-12-09. The two source
identifiers keep the old reader's names (``ARQUIVOS_CLEARING_B3``, ``DATA_ATUALIZACAO``);
``INFERIDO_GRUPO`` is inferred from the table's header. A **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES = FileContract(
    "Update time series — search by trading session",
    "updates_search_by_trading_session_update_time_series",
    ("INFERIDO_GRUPO", "ARQUIVOS_CLEARING_B3", "DATA_ATUALIZACAO"),
    (),
    bool_full_column=True,
)
