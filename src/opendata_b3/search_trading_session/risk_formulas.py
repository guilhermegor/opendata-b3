"""Pesquisa por Pregão risk formulas (``FR{yymmdd}.zip``).

B3's daily list of risk formulas: each body record gives a formula id and its name. The download
is a ZIP holding a ZIP holding the headerless ``FormulasRisco.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is declared here.

Layout document: ``FormulasdeRisco-Atualizado2.xlsx`` (undated).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import RISK_FORMULAS
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


class RiskFormulasReader(_BasePregaoTextReader):
    """Reader for B3's risk formulas file.

    ``RISK_FRMLA_ID`` is a nullable ``Int64``; the name is text (UTF-8, accented). No column is
    a decimal quantity.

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

    str_source_key = "risk_formulas"
    cls_contract = RISK_FORMULAS
    str_member = "FormulasRisco.txt"
    list_columns = ("RCRD_TP", "RISK_FRMLA_ID", "RISK_FRMLA_NM")
    dict_dtypes = {"RCRD_TP": "string", "RISK_FRMLA_ID": "Int64", "RISK_FRMLA_NM": "string"}
    list_date_cols = ("DT_REF",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=FR{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=FR{self.date_ref:%y%m%d}.zip"
