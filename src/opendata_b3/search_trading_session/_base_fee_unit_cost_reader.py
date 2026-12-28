"""Shared projection of the two unit-cost tariff files, ``DI`` (BVBG.044.01) and ``UN`` (043.01).

Both carry a ``FeeUnitCostRpt`` whose ``FeeInstrmInf`` records price one instrument group: the
exchange and registration unit costs, split by day-trade and transaction type. They differ only
in file code and cadence (``DI`` daily, ``UN`` monthly), so the columns live here once.

``STRTGY_LEG_CD``: Present on most records of the live file but absent from the official
layout.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from opendata_b3.search_trading_session._base_fee_file_reader import _BaseFeeFileReader


_ATTRS = "FinInstrmAttrbts"
_AMOUNTS: dict[str, str] = {
    "XCHG_FEE_UNIT_COST": "XchgFeeUnitCost",
    "REGN_FEE_UNIT_COST": "RegnFeeUnitCost",
}

_PATHS: dict[str, tuple[str, ...]] = {
    "SGMT": (f"{_ATTRS}/Sgmt",),
    "MKT": (f"{_ATTRS}/Mkt",),
    "ASST": (f"{_ATTRS}/Asst",),
    "XPRTN_CD": (f"{_ATTRS}/XprtnCd",),
    "DAY_TRAD_IND": ("TradInf/DayTradInd",),
    "TRAD_TX_TP": ("TradInf/TradTxTp",),
    "STRTGY_LEG_CD": ("TradInf/StrtgyLegCd",),
    "BACEN_AUCTN_IND": ("BacenAuctnDtls/BacenAuctnInd",),
}
for _str_col, _str_tag in _AMOUNTS.items():
    _PATHS[_str_col] = (f"{_str_tag}/Amt",)
    _PATHS[f"{_str_col}_CCY"] = (f"{_str_tag}/Amt/@Ccy",)


class _BaseFeeUnitCostReader(_BaseFeeFileReader):
    """Unit-cost tariff reader; a subclass names the file code, source key and contract."""

    bool_abstract_base = True
    str_row_tag = "FeeInstrmInf"
    dict_scalars: Mapping[str, str] = {  # noqa: RUF012 - never mutated
        "RPT_DT": "RptParams/RptDtAndTm/Dt",
        "INITL_APPL_DT": "InitlApplDt/Dt",
        "FNL_APPL_DT": "FnlApplDt/Dt",
    }
    dict_full_paths = _PATHS
    list_date_cols: Sequence[str] = ("RPT_DT", "INITL_APPL_DT", "FNL_APPL_DT")
    list_decimal_cols: Sequence[str] = tuple(_AMOUNTS)
