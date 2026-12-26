"""Pesquisa por Pregão indicator instruments — ``II{yymmdd}.zip`` (BVBG.029.02).

B3's register of economic indicators (rates, indices and the like) used as risk-factor sources.
Laid out by the *Catálogo de Mensagens e Arquivos — Cadastro de Instrumento* v2.6 (24/10/2017,
``bvmf.101.02``). The envelope is the one the instruments file uses, so the download, the nested
ZIP and the choice of the latest snapshot are inherited from
:class:`~opendata_b3.search_trading_session._base_instruments_file_reader._BaseInstrumentsFileReader`;
only the URL, the repeating ``<Inds>`` record and its paths differ.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_indicators import (  # noqa: E501
    INSTRUMENTS_FILE_INDICATORS,
)
from opendata_b3.search_trading_session._base_instruments_file_reader import (
    _BaseInstrumentsFileReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


_PATHS: dict[str, tuple[str, ...]] = {
    "RPT_DT": ("RptParams/RptDtAndTm/Dt",),
    "ACTVTY_IND": ("RptParams/ActvtyInd",),
    "FRQCY": ("RptParams/Frqcy",),
    "NET_POS_ID": ("RptParams/NetPosId",),
    "UPD_TP": ("RptParams/UpdTp",),
    "OTHR_ID": ("InstrmId/OthrId/Id",),
    "OTHR_ID_TP": ("InstrmId/OthrId/Tp/Prtry",),
    "MKT_IDR_CD": ("InstrmId/PlcOfListg/MktIdrCd",),
    "INSTRM_NM": ("InstrmInf/InstrmNm",),
    "INSTRM_DESC": ("InstrmInf/Desc",),
    "SGMT": ("InstrmInf/Sgmt",),
    "MKT": ("InstrmInf/Mkt",),
    "ASST": ("InstrmInf/Asst",),
    "SCTY_CTGY": ("InstrmInf/SctyCtgy",),
    "TP_CD": ("InstrmDtls/EcncIndsInf/TpCd",),
    "ECNC_IND_DESC": ("InstrmDtls/EcncIndsInf/EcncIndDesc",),
    "BASE_CD": ("InstrmDtls/EcncIndsInf/BaseCd",),
    "VAL_TP_CD": ("InstrmDtls/EcncIndsInf/ValTpCd",),
    "NTRY_REF_CD": ("InstrmDtls/EcncIndsInf/NtryRefCd",),
    "DCML_PRCSN": ("InstrmDtls/EcncIndsInf/DcmlPrcsn",),
    "MTRTY": ("InstrmDtls/EcncIndsInf/Mtrty",),
}
_COUNT_COLS: tuple[str, ...] = ("DCML_PRCSN", "MTRTY")


class InstrumentsFileIndicatorsReader(_BaseInstrumentsFileReader):
    """Reader for B3's indicator instruments file (BVBG.029.02).

    Reads the latest snapshot of ``II{yymmdd}.zip`` into one row per indicator. ``DCML_PRCSN``
    (a count of decimal places) and ``MTRTY`` are ``Int64``; no column is a decimal amount.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip`` (the datalake's bronze layer).
        ``None`` (default) uses a temporary directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download; ``None`` uses the seam's own default.
    """

    str_source_key = "instruments_file_indicators"
    cls_contract = INSTRUMENTS_FILE_INDICATORS
    str_row_tag = "Inds"
    dict_common_paths = {}  # noqa: RUF012 - never mutated; every path is declared below
    dict_full_paths = _PATHS
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {  # noqa: RUF012 - never mutated
        **{str_col: "str" for str_col in _PATHS if str_col not in (*_COUNT_COLS, "RPT_DT")},
        **dict.fromkeys(_COUNT_COLS, "Int64"),
    }

    def build_url(self) -> str:
        """Return the ``II{yymmdd}.zip`` download URL for :attr:`date_ref`.

        Returns
        -------
        str
            The Pesquisa por Pregão download URL for the session's indicator file.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=II{self.date_ref:%y%m%d}.zip"
