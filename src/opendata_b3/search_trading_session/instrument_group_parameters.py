"""Pesquisa por Pregão instrument group parameters (``PG{yymmdd}.zip``).

B3's daily parameters per instrument group (market, classification, terms, maturity interval).
The download is a ZIP holding a ZIP holding the headerless ``ParametrosGruposInstrumentos.txt``;
the lifecycle lives in ``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is
declared here.

Layout document: ``ParametrosdeGruposdeInstrumentos-Atualizado.xlsx`` (undated).

``LIQDTY_LIMIT`` (layout field 17.4) was empty in every record of the five
sessions sampled between 2025-11-28 and 2026-12-07, so it is typed as an exact ``Decimal`` that
has never been seen filled.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io

from opendata_b3._internal.config.contracts import INSTRUMENT_GROUP_PARAMETERS
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


_LIST_BOUND_COLS = ("MATRTY_INTRVL_START_DT", "MATRTY_INTRVL_END_DT")


class InstrumentGroupParametersReader(_BasePregaoTextReader):
    """Reader for B3's instrument group parameters file.

    Codes and terms are nullable ``Int64``; ``LIQDTY_LIMIT`` is an exact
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
        "RCRD_TP",
        "INSTRM_GRP_ID",
        "MKT_CD",
        "CLSSFCTN_NM",
        "MIN_CLSNG_TERM",
        "LIQDTY_LIMIT",
        "SUBPRTFL_TERM",
        "STLMT_TERM",
        "STLMT_TERM_AT_MATRTY",
        *_LIST_BOUND_COLS,
        "GENRC_MODEL_INDCTR",
    )
    dict_dtypes = {
        "RCRD_TP": "string",
        "INSTRM_GRP_ID": "Int64",
        "MKT_CD": "Int64",
        "CLSSFCTN_NM": "string",
        "MIN_CLSNG_TERM": "Int64",
        "SUBPRTFL_TERM": "Int64",
        "STLMT_TERM": "Int64",
        "STLMT_TERM_AT_MATRTY": "Int64",
        "GENRC_MODEL_INDCTR": "Int64",
    }
    list_date_cols = ("DT_REF", *_LIST_BOUND_COLS)
    list_decimal_cols = ("LIQDTY_LIMIT",)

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
