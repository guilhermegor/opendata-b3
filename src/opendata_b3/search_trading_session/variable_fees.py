"""Pesquisa por Pregão variable fee information — ``VA{yymmdd}.zip`` (BVBG.024.01).

B3's monthly *Informações Variáveis de Tarifação*. Each ``FeeInf`` record is **one wide row**: the
instrument-group attributes plus up to four optional sub-blocks — other-fee quotation
(``OTHR_FEE_QTN_*``), premium fee (``PRMC_*``), settlement fee (``STTLM_*``) and physical-delivery
settlement rate (``PHYS_DLVRY_RATE``) — each null where the record lacks it. A quotation's
``ConvsIndVal`` is text in the source and read here as ``Decimal``. Monthly: only the first
business day has content, and any other date raises :class:`ValueError`.
"""

from __future__ import annotations

from collections.abc import Mapping

from opendata_b3._internal.config.contracts.search_trading_session.fee_files import VARIABLE_FEES
from opendata_b3.search_trading_session._base_fee_file_reader import _BaseFeeFileReader


_QTN_BLOCKS: dict[str, str] = {
    "OTHR_FEE_QTN": "OthrFeeQtnInf",
    "PRMC_QTN": "PrmcFeeInf/QtnInf",
    "STTLM_QTN": "SttlmFeeInf/QtnInf",
}
_PATHS: dict[str, tuple[str, ...]] = {
    "SGMT": ("FinInstrmAttrbts/Sgmt",),
    "MKT": ("FinInstrmAttrbts/Mkt",),
    "ASST": ("FinInstrmAttrbts/Asst",),
    "PRMC_RDCTN_FCTR": ("PrmcFeeInf/RdctnFctr",),
    "PRMC_DAILY_FIN_VAL": ("PrmcFeeInf/DailyFinVal/Amt",),
    "PRMC_DAILY_FIN_VAL_CCY": ("PrmcFeeInf/DailyFinVal/Amt/@Ccy",),
    "STTLM_CTRCT_VAL": ("SttlmFeeInf/CtrctVal/Amt",),
    "STTLM_CTRCT_VAL_CCY": ("SttlmFeeInf/CtrctVal/Amt/@Ccy",),
    "PHYS_DLVRY_RATE": ("PhysDlvrySttlmFeeInf/Rate",),
}
for _str_pre, _str_base in _QTN_BLOCKS.items():
    _PATHS[f"{_str_pre}_REF_DT"] = (f"{_str_base}/RefDt",)
    _PATHS[f"{_str_pre}_CONVS_IND_VAL"] = (f"{_str_base}/ConvsIndVal",)
    _PATHS[f"{_str_pre}_OTHR_ID"] = (f"{_str_base}/ConvsInd/OthrId/Id",)
    _PATHS[f"{_str_pre}_OTHR_ID_TP"] = (f"{_str_base}/ConvsInd/OthrId/Tp/Prtry",)
    _PATHS[f"{_str_pre}_MKT_IDR_CD"] = (f"{_str_base}/ConvsInd/PlcOfListg/MktIdrCd",)

_DATE_COLS = tuple(f"{str_pre}_REF_DT" for str_pre in _QTN_BLOCKS)
_DECIMAL_COLS = (
    "PRMC_RDCTN_FCTR",
    "PRMC_DAILY_FIN_VAL",
    "STTLM_CTRCT_VAL",
    "PHYS_DLVRY_RATE",
    *(f"{str_pre}_CONVS_IND_VAL" for str_pre in _QTN_BLOCKS),
)


class VariableFeesReader(_BaseFeeFileReader):
    """Reader for B3's monthly variable fee information (BVBG.024.01, ``VA{yymmdd}.zip``).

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

    str_source_key = "variable_fees"
    str_file_code = "VA"
    cls_contract = VARIABLE_FEES
    str_row_tag = "FeeInf"
    dict_scalars: Mapping[str, str] = {  # noqa: RUF012 - never mutated
        "RPT_DT": "RptParams/RptDtAndTm/Dt",
        "VLDTY_FR_DT_TM": "VldtyPrd/FrDtTm",
        "VLDTY_TO_DT_TM": "VldtyPrd/ToDtTm",
    }
    dict_full_paths = _PATHS
    list_date_cols = ("RPT_DT", *_DATE_COLS)
    list_decimal_cols = _DECIMAL_COLS
