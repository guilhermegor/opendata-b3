"""Pesquisa por Pregão standardized instrument groups mapping (``MP{yymmdd}.zip``).

B3's daily mapping of standardized instrument groups to risk formulas and primitive risk factors
(FPR). The download is a ZIP holding a ZIP holding the headerless
``MapeamentoGruposInstrumentosPadronizados.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``, so only the layout is declared here.

B3's layout document lists nine fields; the file served since ``2026-01-05`` has eleven. Both
widths are read: a nine-field record gets the two extra columns null, and any other width is
rejected by the parent's field-count check. Those two fields are **not in B3's layout**; their
names, ``INFERIDO_CLASSE_TRATAMENTO_FPR`` and ``INFERIDO_ID_CONJUNTO_FPR``, are inferred from
the data (evidence in the contract docstring) and the values are read raw.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io

from opendata_b3._internal.config.contracts.search_trading_session.mapping_standardized_instrument_groups import (  # noqa: E501
    MAPPING_STANDARDIZED_INSTRUMENT_GROUPS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


_INT_DOCUMENTED_FIELDS = 9
_LIST_BOUND_COLS = (
    "DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS",
    "DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS",
)


class MappingStandardizedInstrumentGroupsReader(_BasePregaoTextReader):
    """Reader for B3's standardized instrument groups mapping file.

    Codes are exact: every ``*_ID`` column, ``INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO`` and the
    two inferred (not in B3's layout) fields are nullable ``Int64``; the maturity interval bounds
    are ``datetime.date`` (empty for most rows, so nullable). No column is a decimal quantity.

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

    str_source_key = "mapping_standardized_instrument_groups"
    cls_contract = MAPPING_STANDARDIZED_INSTRUMENT_GROUPS
    str_member = "MapeamentoGruposInstrumentosPadronizados.txt"
    list_columns = (
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "ID_DA_FORMULA_DE_RISCO",
        "ID_DO_FPR",
        "ID_DO_QUALIFICADOR",
        "DESCRICAO_DO_QUALIFICADOR",
        "DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS",
        "DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS",
        "INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO",
        "INFERIDO_CLASSE_TRATAMENTO_FPR",
        "INFERIDO_ID_CONJUNTO_FPR",
    )
    dict_dtypes = {
        "TIPO": "string",
        "ID_DO_GRUPO_DE_INSTRUMENTOS": "Int64",
        "ID_DA_FORMULA_DE_RISCO": "Int64",
        "ID_DO_FPR": "Int64",
        "ID_DO_QUALIFICADOR": "Int64",
        "DESCRICAO_DO_QUALIFICADOR": "string",
        "INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO": "Int64",
        "INFERIDO_CLASSE_TRATAMENTO_FPR": "Int64",
        "INFERIDO_ID_CONJUNTO_FPR": "Int64",
    }
    list_date_cols = ("DATA", *_LIST_BOUND_COLS)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=MP{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=MP{self.date_ref:%y%m%d}.zip"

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
        str_text = self._pad_nine_field_records(str_text)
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

    def _pad_nine_field_records(self, str_text: str) -> str:
        """Give every nine-field body record two empty trailing (inferred) fields.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            The text with nine-field ``02`` records extended by two empty fields; every other
            line is untouched, so the parent still rejects any other width.
        """
        sep = self.str_csv_sep
        list_lines = []
        for str_line in str_text.split("\n"):
            str_body = str_line.removesuffix("\r")
            list_fields = str_body.split(sep)
            bool_short = (
                list_fields[0] == self.str_body_type and len(list_fields) == _INT_DOCUMENTED_FIELDS
            )
            list_lines.append(str_body + sep * 2 if bool_short else str_line)
        return "\n".join(list_lines)
