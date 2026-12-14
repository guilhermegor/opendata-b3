"""Pesquisa por Pregão instrument group parameters (``PG{yymmdd}.zip``).

B3's daily parameters per instrument group (market, classification, terms, maturity interval).
The download is a ZIP holding a ZIP holding the headerless ``ParametrosGruposInstrumentos.txt``;
the lifecycle lives in ``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is
declared here.

Layout document: ``ParametrosdeGruposdeInstrumentos-Atualizado.xlsx`` (undated).

``LIMITE_DE_LIQUIDEZ`` (layout field 17.4) was empty in every record of the five
sessions sampled between 2025-11-28 and 2026-12-07, so it is typed as an exact ``Decimal`` that
has never been seen filled.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io

from opendata_b3._internal.config.contracts.search_trading_session.instrument_group_parameters import (  # noqa: E501
    INSTRUMENT_GROUP_PARAMETERS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


_LIST_BOUND_COLS = (
    "DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS",
    "DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS",
)


class InstrumentGroupParametersReader(_BasePregaoTextReader):
    """Reader for B3's instrument group parameters file.

    Codes and terms are nullable ``Int64``; ``LIMITE_DE_LIQUIDEZ`` is an exact
    :class:`decimal.Decimal`; the maturity interval bounds are ``datetime.date`` (empty for
    nearly every row, so nullable).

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

    str_source_key = "instrument_group_parameters"
    cls_contract = INSTRUMENT_GROUP_PARAMETERS
    str_member = "ParametrosGruposInstrumentos.txt"
    list_columns = (
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "MERCADO",
        "NOME_DA_CLASSIFICACAO",
        "PRAZO_MINIMO_PARA_ENCERRAMENTO",
        "LIMITE_DE_LIQUIDEZ",
        "PRAZO_PARA_SUBCARTEIRA",
        "PRAZO_DE_LIQUIDACAO",
        "PRAZO_DE_LIQUIDACAO_NO_VENCIMENTO",
        *_LIST_BOUND_COLS,
        "INDICADOR_MODELO_GENERICO",
    )
    dict_dtypes = {
        "TIPO": "string",
        "ID_DO_GRUPO_DE_INSTRUMENTOS": "Int64",
        "MERCADO": "Int64",
        "NOME_DA_CLASSIFICACAO": "string",
        "PRAZO_MINIMO_PARA_ENCERRAMENTO": "Int64",
        "PRAZO_PARA_SUBCARTEIRA": "Int64",
        "PRAZO_DE_LIQUIDACAO": "Int64",
        "PRAZO_DE_LIQUIDACAO_NO_VENCIMENTO": "Int64",
        "INDICADOR_MODELO_GENERICO": "Int64",
    }
    str_header_date_col = "DATA"
    list_date_cols = ("DATA", *_LIST_BOUND_COLS)
    list_decimal_cols = ("LIMITE_DE_LIQUIDEZ",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=PG{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=PG{self.date_ref:%y%m%d}.zip"

    def _to_csv(self, str_text: str) -> str:
        """Render the headered CSV, with the maturity bounds rewritten ``dd/mm/aaaa`` to ISO.

        The generic date parse would read an ambiguous ``05/06/2017`` month-first, so the two
        interval bounds are made unambiguous here, before the typed read.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            The parent's CSV with the two bound columns in ISO form (empty stays empty).
        """
        sep = self.str_csv_sep
        list_rows = list(csv.reader(io.StringIO(super()._to_csv(str_text)), delimiter=sep))
        list_idx = [list_rows[0].index(s) for s in _LIST_BOUND_COLS]
        for list_row in list_rows[1:]:
            for int_idx in list_idx:
                if list_row[int_idx]:
                    list_row[int_idx] = (
                        datetime.strptime(list_row[int_idx], "%d/%m/%Y").date().isoformat()
                    )
        buf_out = io.StringIO()
        csv.writer(buf_out, delimiter=sep, lineterminator="\n").writerows(list_rows)
        return buf_out.getvalue()
