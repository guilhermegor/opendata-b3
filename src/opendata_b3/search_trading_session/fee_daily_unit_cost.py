"""Pesquisa por Pregão daily unit cost of fees — ``DI{yymmdd}.zip`` (BVBG.044.01).

B3's daily unit-cost table (*Custo Unitário Diário de Tarifação*): per instrument group, the
exchange and registration fee per contract, split by day trade and transaction type. The report
date (``RPT_DT``) is the **previous** session's, and ``INITL_APPL_DT`` / ``FNL_APPL_DT`` bound the
period the costs apply to. Amounts are ``Decimal`` with a companion ``<COL>_CCY`` column.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.fee_files import (
    FEE_DAILY_UNIT_COST,
)
from opendata_b3.search_trading_session._base_fee_unit_cost_reader import _BaseFeeUnitCostReader


class FeeDailyUnitCostReader(_BaseFeeUnitCostReader):
    """Reader for B3's daily unit cost of fees (BVBG.044.01, ``DI{yymmdd}.zip``).

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary one.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "fee_daily_unit_cost"
    str_file_code = "DI"
    cls_contract = FEE_DAILY_UNIT_COST
