"""Shared lifecycle for the Pesquisa por Pregão ``.txt`` files with a bare-date first line.

Some trading-session files (``LD`` daily liquidity limits) arrive as a ZIP holding another ZIP,
which holds one ``;``-delimited ``.txt`` with **no column header**. Its first line is a bare date
(``04/12/2026``) and every other line is a record whose fields are named only in B3's layout. Each
record ends in a ``;`` — a **terminator**, not a column: ``BVMF;8;409606;DI1F27;1066300;`` has five
fields.

:class:`_BasePregaoTerminatedTextReader` splits each record through the overridable
:meth:`_split_record` hook (by default: strips the terminator, checks the field count) and writes
a ``.csv`` whose first line is the declared column names and whose rows carry the first line's date
as a leading column; the inherited ``_BasePregaoReader.read`` then reads it unchanged. A sibling
file with the same shape but another record rule (``LA`` has no terminator) overrides
:meth:`_BasePregaoTerminatedTextReader._split_record` only. The class is a sibling of
``_BasePregaoTextReader`` (``01``/``02`` record types, no terminator) rather than a change to it,
so the readers already built on that base are untouched.

The ``.txt`` is decoded as strict UTF-8: a stray Latin-1 byte should fail loudly, not be misread.
"""

from __future__ import annotations

from collections.abc import Sequence
import csv
from datetime import datetime
import io
from pathlib import Path

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.text import lf_numbered_lines
from opendata_b3.search_trading_session._base_pregao_reader import _BasePregaoReader


_DATE_AND_ONE_RECORD: int = 2
_REQUIRED_TERMINATED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "cls_contract",
    "dict_dtypes",
    "str_member",
    "list_columns",
)


class _BasePregaoTerminatedTextReader(_BasePregaoReader):
    """Base for a trading-session ``.txt`` with a bare-date first line and delimited records.

    ``str_source_key``: The parent's creation-time guard also runs for this intermediate base, so
    the attributes it requires get inert placeholders here; _REQUIRED_TERMINATED_ATTRS rejects a
    subclass keeping one.

    Attributes
    ----------
    str_member : str
        Exact file name of the ``.txt`` inside the (nested) archive.
    list_columns : sequence of str
        Names of the record's fields, in file order, **excluding** any trailing terminator.
    str_header_date_col : str
        Name of the column that carries the first line's date on every row.
    str_header_date_format : str
        :func:`datetime.datetime.strptime` format of the first line (B3 sends ``dd/mm/aaaa``).
    bool_records_required : bool
        Whether a file holding only the date line is an error; by default it reads as an empty
        frame.
    """

    str_source_key: str = None  # type: ignore[assignment]
    cls_contract: FileContract = None  # type: ignore[assignment]
    dict_dtypes: dict[str, str] = None  # type: ignore[assignment]
    str_member: str = None  # type: ignore[assignment]
    list_columns: Sequence[str] = None  # type: ignore[assignment]

    str_header_date_col: str = "DATA"
    str_header_date_format: str = "%d/%m/%Y"
    bool_records_required: bool = False

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail loudly at subclass creation if a file-specific attribute is missing.

        Parameters
        ----------
        **kwargs : object
            Forwarded to the parent hook.

        Raises
        ------
        NotImplementedError
            If the subclass does not set every attribute in :data:`_REQUIRED_TERMINATED_ATTRS`.
        """
        super().__init_subclass__(**kwargs)
        list_missing = [s for s in _REQUIRED_TERMINATED_ATTRS if getattr(cls, s, None) is None]
        if list_missing:
            raise NotImplementedError(
                f"{cls.__name__} must set class attribute(s): {', '.join(list_missing)}"
            )

    def locate_table(self, path_download: Path) -> Path:
        """Extract the nested ``.txt`` and write the headered CSV the base reads.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded outer archive.

        Returns
        -------
        pathlib.Path
            The generated ``.csv``, beside the extracted files.
        """
        path_txt = super().locate_table(path_download)
        str_text = path_txt.read_text(encoding="utf-8")
        path_csv = path_txt.with_suffix(".csv")
        path_csv.write_text(self._to_csv(str_text), encoding="utf-8")
        return path_csv

    def _to_csv(self, str_text: str) -> str:
        """Render a headered CSV from the bare-date line and the records after it.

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
            If the file is empty, holds only the date line while :attr:`bool_records_required`
            is set, the first line is not a date, or :meth:`_split_record` rejects a record.
        """
        list_lines = lf_numbered_lines(str_text)
        self._require_content(list_lines)
        str_iso_date = self._header_date(list_lines[0][1])
        buf_out = io.StringIO()
        cls_writer = csv.writer(buf_out, delimiter=self.str_csv_sep, lineterminator="\n")
        cls_writer.writerow([self.str_header_date_col, *self.list_columns])
        cls_writer.writerows(
            [str_iso_date, *self._split_record(str_line, int_line=int_line)]
            for int_line, str_line in list_lines[1:]
        )
        return buf_out.getvalue()

    def _require_content(self, list_lines: list[tuple[int, str]]) -> None:
        """Refuse an empty file, or one without the records it must have.

        Parameters
        ----------
        list_lines : list of tuple of (int, str)
            The non-blank lines.
        """
        self._require_lines(list_lines)
        self._require_records(list_lines)

    def _require_lines(self, list_lines: list[tuple[int, str]]) -> None:
        """Refuse an empty file.

        Parameters
        ----------
        list_lines : list of tuple of (int, str)
            The non-blank lines.

        Raises
        ------
        ValueError
            If there is none.
        """
        if not list_lines:
            raise ValueError(f"{self.str_member}: empty file")

    def _require_records(self, list_lines: list[tuple[int, str]]) -> None:
        """Refuse a date line alone, when records are required.

        Parameters
        ----------
        list_lines : list of tuple of (int, str)
            The non-blank lines.

        Raises
        ------
        ValueError
            If there is no record.
        """
        if self.bool_records_required and len(list_lines) < _DATE_AND_ONE_RECORD:
            raise ValueError(f"{self.str_member}: no records after the date line")

    def _header_date(self, str_line: str) -> str:
        """Return the ISO date of the first line.

        The file is decoded as plain UTF-8, so a BOM (U+FEFF) would stay on the first line.

        Parameters
        ----------
        str_line : str
            The first line.

        Returns
        -------
        str
            The ISO date.

        Raises
        ------
        ValueError
            If the line is not a date.
        """
        str_date_line = str_line.removeprefix("\N{ZERO WIDTH NO-BREAK SPACE}").strip()
        try:
            dt_header = datetime.strptime(str_date_line, self.str_header_date_format)
        except ValueError as err:
            raise ValueError(f"{self.str_member}: first line is not a date") from err
        return dt_header.date().isoformat()

    def _split_record(self, str_line: str, *, int_line: int) -> list[str]:
        """Return the fields of one record, checking its terminator and field count.

        The terminator rule lives here so a file that differs only in it overrides this one
        hook and inherits the rest of :meth:`_to_csv`. This default demands the ``;``
        terminator and drops it.

        Parameters
        ----------
        str_line : str
            One non-blank record line, without its line ending.
        int_line : int
            Its physical (1-based) line number in the file, blank lines included.

        Returns
        -------
        list of str
            Exactly ``len(list_columns)`` fields, in file order.

        Raises
        ------
        ValueError
            If the record does not end in the ``;`` terminator, has a value after the last
            documented field, or has fewer fields than :attr:`list_columns`.
        """
        list_fields = str_line.split(self.str_csv_sep)
        self._require_nothing_extra(list_fields, int_line=int_line)
        self._require_terminator(list_fields, int_line=int_line)
        list_fields.pop()
        self._require_field_count(list_fields, int_line=int_line)
        return list_fields

    def _require_nothing_extra(self, list_fields: list[str], *, int_line: int) -> None:
        """Refuse a value after the last documented field.

        Parameters
        ----------
        list_fields : list of str
            The split line.
        int_line : int
            Line number.

        Raises
        ------
        ValueError
            If there is one.
        """
        int_cols = len(self.list_columns)
        if len(list_fields) > int_cols + 1 or (
            len(list_fields) == int_cols + 1 and list_fields[-1]
        ):
            raise ValueError(
                f"{self.str_member} line {int_line}: value after the last documented "
                f"field ({len(list_fields)} parts, layout has {int_cols} fields)"
            )

    def _require_terminator(self, list_fields: list[str], *, int_line: int) -> None:
        """Refuse a line that does not end in the separator.

        Parameters
        ----------
        list_fields : list of str
            The split line.
        int_line : int
            Line number.

        Raises
        ------
        ValueError
            If it does not.
        """
        if list_fields[-1]:
            raise ValueError(
                f"{self.str_member} line {int_line}: no {self.str_csv_sep!r} terminator"
            )

    def _require_field_count(self, list_fields: list[str], *, int_line: int) -> None:
        """Refuse a short line.

        Parameters
        ----------
        list_fields : list of str
            The fields.
        int_line : int
            Line number.

        Raises
        ------
        ValueError
            If fields are missing.
        """
        int_cols = len(self.list_columns)
        if len(list_fields) < int_cols:
            raise ValueError(
                f"{self.str_member} line {int_line}: {len(list_fields)} fields, "
                f"layout has {int_cols}"
            )
