"""Pesquisa por Pregão unit cost of fees — ``UN{yymmdd}.zip`` (BVBG.043.01).

The monthly sibling of the daily table (*Custo Unitário de Tarifação*): same record, published
only on the month's first business day. Any other date returns an empty archive, which this
reader reports as an explicit :class:`ValueError` rather than an empty frame. Records may carry a
rollover block (``RLVR_*``): its period and exchange/registration costs.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.fee_files import FEE_UNIT_COST
from opendata_b3.search_trading_session._base_fee_unit_cost_reader import (
    _AMOUNTS,
    _PATHS,
    _BaseFeeUnitCostReader,
)


_RLVR_AMOUNTS: dict[str, str] = {
    "RLVR_XCHG_FEE_UNIT_COST": "RlvrXchgFeeUnitCost",
    "RLVR_REGN_FEE_UNIT_COST": "RlvrRegnFeeUnitCost",
}
_RLVR_PATHS: dict[str, tuple[str, ...]] = {
    "RLVR_INITL_DT": ("RlvrInitlDt/Dt",),
    "RLVR_FNL_DT": ("RlvrFnlDt/Dt",),
}
for _str_col, _str_tag in _RLVR_AMOUNTS.items():
    _RLVR_PATHS[_str_col] = (f"{_str_tag}/Amt",)
    _RLVR_PATHS[f"{_str_col}_CCY"] = (f"{_str_tag}/Amt/@Ccy",)


class FeeUnitCostReader(_BaseFeeUnitCostReader):
    """Reader for B3's monthly unit cost of fees (BVBG.043.01, ``UN{yymmdd}.zip``).

    Parameters
    ----------
    date_ref : datetime.date
        Session to read; only the first business day of a month has content.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary one.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "fee_unit_cost"
    str_file_code = "UN"
    cls_contract = FEE_UNIT_COST
    dict_full_paths = {**_PATHS, **_RLVR_PATHS}
    list_date_cols = (*_BaseFeeUnitCostReader.list_date_cols, "RLVR_INITL_DT", "RLVR_FNL_DT")
    list_decimal_cols = (*_AMOUNTS, *_RLVR_AMOUNTS)
