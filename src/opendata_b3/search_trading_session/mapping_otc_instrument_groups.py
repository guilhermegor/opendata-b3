"""Pesquisa por Pregão OTC instrument groups mapping (``MO{yymmdd}.zip``).

B3's daily mapping of OTC instrument groups to the underlying instrument, risk formula and
primitive risk factor (FPR). The download is a ZIP holding a ZIP holding the headerless
``MapeamentoGruposInstrumentosOTC.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is declared here.

Layout document: ``MapeamentodeGruposdeInstrumentosOTC-Atualizado2.xlsx`` (undated). The file has
nine fields per record in every observed session, matching the document.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.mapping_otc_instrument_groups import (  # noqa: E501
    MAPPING_OTC_INSTRUMENT_GROUPS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


class MappingOtcInstrumentGroupsReader(_BasePregaoTextReader):
    """Reader for B3's OTC instrument groups mapping file.

    Codes are exact: ``ID_DO_GRUPO_DE_INSTRUMENTOS``, ``ID_DA_FORMULA_DE_RISCO``,
    ``ID_DO_FPR`` and ``ID_DO_QUALIFICADOR`` are nullable ``Int64``; the underlying id is
    text because it may be an ISIN. No column is a decimal quantity.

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
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "IDENTIFICACAO_DA_CAMARA_DO_ATIVO_OBJETO",
        "IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO",
        "ORIGEM_DO_INSTRUMENTO_DO_ATIVO_OBJETO",
        "ID_DA_FORMULA_DE_RISCO",
        "ID_DO_FPR",
        "ID_DO_QUALIFICADOR",
        "DESCRICAO_DO_QUALIFICADOR",
    )
    dict_dtypes = {
        "TIPO": "string",
        "ID_DO_GRUPO_DE_INSTRUMENTOS": "Int64",
        "IDENTIFICACAO_DA_CAMARA_DO_ATIVO_OBJETO": "string",
        "IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO": "string",
        "ORIGEM_DO_INSTRUMENTO_DO_ATIVO_OBJETO": "string",
        "ID_DA_FORMULA_DE_RISCO": "Int64",
        "ID_DO_FPR": "Int64",
        "ID_DO_QUALIFICADOR": "Int64",
        "DESCRICAO_DO_QUALIFICADOR": "string",
    }
    str_header_date_col = "DATA"
    list_date_cols = ("DATA",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=MO{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=MO{self.date_ref:%y%m%d}.zip"
