"""Pesquisa por Pregão standardized instrument groups (``AI{yymmdd}.zip``).

B3's daily assignment of each standardized instrument to its instrument group. The download is a
ZIP holding a ZIP holding the headerless ``AgrupamentoInstrumentosPadronizados.txt`` (about
100,000 records per session); the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is declared here.

Layout document: ``AgrupamentodeInstrumentosPadronizados-Atualizado2.xlsx`` (undated). This is
not the ``MP`` mapping file (``MappingStandardizedInstrumentGroupsReader``): it only links an
instrument to a group.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.standardized_instrument_groups import (  # noqa: E501
    STANDARDIZED_INSTRUMENT_GROUPS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


class StandardizedInstrumentGroupsReader(_BasePregaoTextReader):
    """Reader for B3's standardized instrument groups file.

    ``ID_DO_GRUPO_DE_INSTRUMENTOS`` is a nullable ``Int64``; the instrument id is text because it
    may be an ISIN or a 12-digit id. No column is a decimal quantity.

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

    str_source_key = "standardized_instrument_groups"
    cls_contract = STANDARDIZED_INSTRUMENT_GROUPS
    str_member = "AgrupamentoInstrumentosPadronizados.txt"
    list_columns = (
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "IDENTIFICACAO_DA_CAMARA",
        "IDENTIFICACAO_DO_INSTRUMENTO",
        "ORIGEM_DO_INSTRUMENTO",
    )
    dict_dtypes = {
        "TIPO": "string",
        "ID_DO_GRUPO_DE_INSTRUMENTOS": "Int64",
        "IDENTIFICACAO_DA_CAMARA": "string",
        "IDENTIFICACAO_DO_INSTRUMENTO": "string",
        "ORIGEM_DO_INSTRUMENTO": "string",
    }
    str_header_date_col = "DATA"
    list_date_cols = ("DATA",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=AI{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=AI{self.date_ref:%y%m%d}.zip"
