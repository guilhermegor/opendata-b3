"""Pesquisa por Pregão OTC instrument groups mapping (``MO{yymmdd}.zip``).

B3's daily mapping of OTC instrument groups to the underlying instrument, risk formula and
primitive risk factor (FPR). The download is a ZIP holding a ZIP holding the headerless
``MapeamentoGruposInstrumentosOTC.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is declared here.

Layout document: ``MapeamentodeGruposdeInstrumentosOTC-Atualizado2.xlsx`` (undated). The file has
nine fields per record in every observed session, matching the document.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import MAPPING_OTC_INSTRUMENT_GROUPS
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


class MappingOtcInstrumentGroupsReader(_BasePregaoTextReader):
    """Reader for B3's OTC instrument groups mapping file.

    Codes are exact: ``INSTRM_GRP_ID``, ``RISK_FRMLA_ID``, ``FPR_ID`` and ``QLFR_ID`` are
    nullable ``Int64``; the underlying instrument id is text because it may be an ISIN. No column
    is a decimal quantity.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary
        directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "mapping_otc_instrument_groups"
    cls_contract = MAPPING_OTC_INSTRUMENT_GROUPS
    str_member = "MapeamentoGruposInstrumentosOTC.txt"
    list_columns = (
        "RCRD_TP",
        "INSTRM_GRP_ID",
        "UNDRLYG_CHMBR_ID",
        "UNDRLYG_INSTRM_ID",
        "UNDRLYG_INSTRM_ORIGIN",
        "RISK_FRMLA_ID",
        "FPR_ID",
        "QLFR_ID",
        "QLFR_DESC",
    )
    dict_dtypes = {
        "RCRD_TP": "string",
        "INSTRM_GRP_ID": "Int64",
        "UNDRLYG_CHMBR_ID": "string",
        "UNDRLYG_INSTRM_ID": "string",
        "UNDRLYG_INSTRM_ORIGIN": "string",
        "RISK_FRMLA_ID": "Int64",
        "FPR_ID": "Int64",
        "QLFR_ID": "Int64",
        "QLFR_DESC": "string",
    }
    list_date_cols = ("DT_REF",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=MO{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=MO{self.date_ref:%y%m%d}.zip"
