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

    Codes are exact: ``ID_DO_FPR``, ``FORMATO_DE_VARIACAO``, ``ID_DO_GRUPO_DE_FPR`` (empty for some
    factors, so nullable), ``BASE``, ``BASE_DE_INTERPOLACAO`` and ``CRITERIO_DE_CAPITALIZACAO`` are
    nullable ``Int64``; ``IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR`` is text because it may be an
    ISIN. No column is a decimal quantity.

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
        "TIPO",
        "ID_DO_FPR",
        "NOME_DO_FPR",
        "FORMATO_DE_VARIACAO",
        "ID_DO_GRUPO_DE_FPR",
        "IDENTIFICACAO_DA_CAMARA_DO_INDICADOR",
        "IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR",
        "ORIGEM_DO_INSTRUMENTO_DO_INDICADO",
        "BASE",
        "BASE_DE_INTERPOLACAO",
        "CRITERIO_DE_CAPITALIZACAO",
    )
    dict_dtypes = {
        "TIPO": "string",
        "ID_DO_FPR": "Int64",
        "NOME_DO_FPR": "string",
        "FORMATO_DE_VARIACAO": "Int64",
        "ID_DO_GRUPO_DE_FPR": "Int64",
        "IDENTIFICACAO_DA_CAMARA_DO_INDICADOR": "string",
        "IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR": "string",
        "ORIGEM_DO_INSTRUMENTO_DO_INDICADO": "string",
        "BASE": "Int64",
        "BASE_DE_INTERPOLACAO": "Int64",
        "CRITERIO_DE_CAPITALIZACAO": "Int64",
    }
    list_date_cols = ("DATA",)

    def read(self) -> pd.DataFrame:
        """Read the file and append a readable name for each factor.

        ``NOME_DO_FPR`` is a 15-character mnemonic in B3's layout, not a description. Two columns
        are
        appended (B3 publishes no layout for them, hence the ``INFERIDO_`` prefix):
        ``INFERIDO_FPR_DESCR`` and ``INFERIDO_FPR_DESCR_FONTE``. Names come only from B3's e-mail
        of 10/08/2026 (see :mod:`._primitive_risk_factor_names`); a factor that statement does not
        cover gets ``<NA>``. Every row and every original column, ``NOME_DO_FPR`` included, is
        kept.

        Returns
        -------
        pd.DataFrame
            The base frame plus the two name columns.
        """
        df_out = super().read()
        return pd.concat([df_out, name_factors(df_out["NOME_DO_FPR"])], axis=1)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=FP{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=FP{self.date_ref:%y%m%d}.zip"
