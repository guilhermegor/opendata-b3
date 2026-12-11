"""Pesquisa por Pregão other daily liquidity limits (``LA{yymmdd}.zip``).

B3's additional daily liquidity limit per instrument and clearing house. The download is a ZIP
holding a ZIP holding the headerless ``LLDAdicional.txt``. It shares the ZIP-in-ZIP and bare-date
first line of the ``LD`` file, so the lifecycle lives in
``_base_pregao_terminated_text_reader._BasePregaoTerminatedTextReader``; unlike ``LD`` its records
carry six fields and **no** ``;`` terminator, so only the record check is replaced here.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io
import re

from opendata_b3._internal.config.contracts import OTHER_DAILY_LIQUIDITY_LIMITS
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_terminated_text_reader import (
    _BasePregaoTerminatedTextReader,
)


# A plain non-negative decimal: no sign, exponent, NaN or Infinity, all of which Decimal accepts
# (and the typing step would turn NaN into a missing value). The 13.4 precision is not enforced:
# it is assumed from LD, so a longer value should load, not fail.
_RE_LIMIT = re.compile(r"[0-9]+(?:\.[0-9]+)?")


class OtherDailyLiquidityLimitsReader(_BasePregaoTerminatedTextReader):
    """Reader for B3's other (additional) daily liquidity limits file.

    The first five output columns (``DATA`` and the four identifiers) follow B3's layout labels
    (``Layout Limites de Liquidez Diária``, which describes the ``LD`` file). That layout
    documents five fields; the file carries six and the last two are **not in B3's layout**:
    ``INFERIDO_CAMPO_5`` (always ``0``, kept as text) and ``INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL``,
    an exact :class:`decimal.Decimal` parsed from the source text, never via ``float`` (the
    ``13.4`` precision is assumed, borrowed from ``LD``; every observed value is an integer).
    The sixth field is *not* the ``LD`` ``Limite de Liquidez``: it is ``0`` for nearly every
    instrument, where ``LD`` holds a limit (evidence in the contract docstring). The identifiers
    stay text so no leading zero or symbol is lost, and every field is stripped of surrounding
    whitespace. A record with a ``;`` terminator, a value past the sixth field, fewer than six
    fields, an empty field or a limit that is not a plain non-negative decimal (a sign, an
    exponent, ``NaN`` or ``Infinity``) raises ``ValueError``; the message carries the physical
    line number, blank lines included.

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

    str_source_key = "other_daily_liquidity_limits"
    cls_contract = OTHER_DAILY_LIQUIDITY_LIMITS
    str_member = "LLDAdicional.txt"
    str_header_date_col = "DATA"
    list_columns = (
        "IDENTIFICACAO_CAMARA",
        "ORIGEM_INSTRUMENTO",
        "IDENTIFICACAO_INSTRUMENTO",
        "SIMBOLO_INSTRUMENTO",
        "INFERIDO_CAMPO_5",
        "INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL",
    )
    dict_dtypes = {
        "IDENTIFICACAO_CAMARA": "string",
        "ORIGEM_INSTRUMENTO": "string",
        "IDENTIFICACAO_INSTRUMENTO": "string",
        "SIMBOLO_INSTRUMENTO": "string",
        "INFERIDO_CAMPO_5": "string",
    }
    list_date_cols = ("DATA",)
    list_decimal_cols = ("INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=LA{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=LA{self.date_ref:%y%m%d}.zip"

    def _to_csv(self, str_text: str) -> str:
        """Render a headered CSV from the bare-date line and the six-field records.

        Replaces the parent's check, which demands a ``;`` terminator this file does not have:
        here a trailing ``;`` makes a seventh, empty part and is rejected like any other value
        past the last field. An empty field is rejected too: a five-field record that keeps the
        layout's terminator (``…;15180;``) also splits into six parts, and would otherwise shift
        the limit into ``INFERIDO_CAMPO_5``.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            ``DATA;<columns…>`` then one line per record, the date in ISO form.

        Raises
        ------
        ValueError
            If the file is empty or holds only the date line, the first line is not a date, a
            record does not have exactly the six documented-plus-inferred fields, a field is
            empty, or the limit is not a plain non-negative decimal (a sign, an exponent, ``NaN``
            or ``Infinity`` is rejected).
        """
        sep = self.str_csv_sep
        # Only LF ends a record: str.splitlines() would also cut on the C0/C1 separators and
        # the Unicode line and paragraph separators (U+2028, U+2029).
        # Lines are numbered before the blank ones are skipped, so errors name the file line.
        list_lines = [
            (int_line, s.removesuffix("\r"))
            for int_line, s in enumerate(str_text.split("\n"), start=1)
        ]
        list_lines = [(int_line, s) for int_line, s in list_lines if s.strip()]
        if not list_lines:
            raise ValueError(f"{self.str_member}: empty file")
        if len(list_lines) < 2:
            raise ValueError(f"{self.str_member}: no records after the date line")
        # The base decodes plain UTF-8, so a BOM (U+FEFF) would stay on the first line.
        str_date_line = list_lines[0][1].removeprefix("\N{ZERO WIDTH NO-BREAK SPACE}").strip()
        try:
            str_date = datetime.strptime(str_date_line, self.str_header_date_format).date()
        except ValueError as err:
            raise ValueError(f"{self.str_member}: first line is not a date") from err
        int_cols = len(self.list_columns)
        buf_out = io.StringIO()
        cls_writer = csv.writer(buf_out, delimiter=sep, lineterminator="\n")
        cls_writer.writerow([self.str_header_date_col, *self.list_columns])
        for int_line, str_line in list_lines[1:]:
            list_fields = [s.strip() for s in str_line.split(sep)]
            if len(list_fields) != int_cols:
                raise ValueError(
                    f"{self.str_member} line {int_line}: {len(list_fields)} fields, expected "
                    f"{int_cols} (B3's layout documents 5; the file keeps 4 of them "
                    "plus two INFERIDO_ fields)"
                )
            if not all(list_fields):
                raise ValueError(f"{self.str_member} line {int_line}: empty field")
            if not _RE_LIMIT.fullmatch(list_fields[-1]):
                raise ValueError(
                    f"{self.str_member} line {int_line}: limit {list_fields[-1]!r} is not a "
                    "non-negative decimal"
                )
            cls_writer.writerow([str_date.isoformat(), *list_fields])
        return buf_out.getvalue()
