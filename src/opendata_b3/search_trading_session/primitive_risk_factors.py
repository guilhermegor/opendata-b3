"""Pesquisa por Pregão primitive risk factors (``FP{yymmdd}.zip``).

B3's daily list of primitive risk factors (FPR): each body record names a factor, its variation
format, its group, and the indicator instrument it is read from. The download is a ZIP holding a
ZIP holding the headerless ``FatoresPrimitivosRisco.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is declared here.

Layout document: ``FatoresPrimitivosdeRisco-Atualizado2.xlsx`` (undated). ``NOME_FPR`` is
``Alfanumerico(15)`` there — a mnemonic; readable names come from B3's e-mail of 10/08/2026
(see ``_primitive_risk_factor_names``).
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.search_trading_session.primitive_risk_factors import (
    PRIMITIVE_RISK_FACTORS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader
from opendata_b3.search_trading_session._primitive_risk_factor_names import name_factors


class PrimitiveRiskFactorsReader(_BasePregaoTextReader):
    """Reader for B3's primitive risk factors file.

    Codes are exact: ``FPR_ID``, ``VAR_FRMT``, ``FPR_GRP_ID`` (empty for some factors, so
    nullable), ``BASE``, ``INTRPLTN_BASE`` and ``CAPTLZTN_CRIT`` are nullable ``Int64``;
    ``INDCTR_INSTRM_ID`` is text because it may be an ISIN. No column is a decimal quantity.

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

    str_source_key = "primitive_risk_factors"
    cls_contract = PRIMITIVE_RISK_FACTORS
    str_member = "FatoresPrimitivosRisco.txt"
    list_columns = (
        "RCRD_TP",
        "FPR_ID",
        "FPR_NM",
        "VAR_FRMT",
        "FPR_GRP_ID",
        "INDCTR_CHMBR_ID",
        "INDCTR_INSTRM_ID",
        "INDCTR_INSTRM_ORIGIN",
        "BASE",
        "INTRPLTN_BASE",
        "CAPTLZTN_CRIT",
    )
    dict_dtypes = {
        "RCRD_TP": "string",
        "FPR_ID": "Int64",
        "FPR_NM": "string",
        "VAR_FRMT": "Int64",
        "FPR_GRP_ID": "Int64",
        "INDCTR_CHMBR_ID": "string",
        "INDCTR_INSTRM_ID": "string",
        "INDCTR_INSTRM_ORIGIN": "string",
        "BASE": "Int64",
        "INTRPLTN_BASE": "Int64",
        "CAPTLZTN_CRIT": "Int64",
    }
    list_date_cols = ("DT_REF",)

    def read(self) -> pd.DataFrame:
        """Read the file and append a readable name for each factor.

        ``FPR_NM`` is a 15-character mnemonic in B3's layout, not a description. Two columns are
        appended (B3 publishes no layout for them, hence the ``INFERIDO_`` prefix):
        ``INFERIDO_FPR_DESCR`` and ``INFERIDO_FPR_DESCR_FONTE``. Names come only from B3's e-mail
        of 10/08/2026 (see :mod:`._primitive_risk_factor_names`); a factor that statement does not
        cover gets ``<NA>``. Every row and every original column, ``FPR_NM`` included, is kept.

        Returns
        -------
        pd.DataFrame
            The base frame plus the two name columns.
        """
        df_out = super().read()
        return pd.concat([df_out, name_factors(df_out["FPR_NM"])], axis=1)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=FP{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=FP{self.date_ref:%y%m%d}.zip"
