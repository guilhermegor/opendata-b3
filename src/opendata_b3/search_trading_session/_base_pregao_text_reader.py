"""Shared lifecycle for the Pesquisa por Pregão datasets shipped as a headerless ``.txt``.

Several trading-session files (``FP`` primitive risk factors, among others) arrive as a ZIP
holding another ZIP, which holds one ``;``-delimited ``.txt`` with **no column header**. Its first
line is a header record (``01;04/12/2026`` — record type, reference date) and every other line is
a body record (``02;…``) whose fields are named only in B3's layout document.

:class:`_BasePregaoTextReader` turns that into the table the inherited lifecycle already reads:
it reaches the nested ``.txt``, splits the header record from the rows, and writes a ``.csv``
whose first line is the declared column names and whose rows carry the header record's date as a
leading column. ``_BasePregaoReader.read``
then reads that CSV through ``read_table`` unchanged — the seam reads a headerless file only
through ``list_columns``, which the inherited ``read`` does not pass, so a generated header line
is the one route that leaves both the seam and the base untouched.

A concrete reader declares only the file-specific parts as class attributes (:attr:`str_member`,
:attr:`list_columns`, and the header-date column) beside the base's own contract and dtypes.

The ``.txt`` is decoded as strict UTF-8: a real ``FP261204`` file is pure ASCII, and a stray
Latin-1 byte in a later session should fail loudly instead of being silently misread.
"""

from __future__ import annotations

from collections.abc import Sequence
import csv
from datetime import datetime
import io
from pathlib import Path

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.text import lf_lines
from opendata_b3.search_trading_session._base_pregao_reader import _BasePregaoReader


_REQUIRED_TEXT_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "cls_contract",
    "dict_dtypes",
    "str_member",
    "list_columns",
)


class _BasePregaoTextReader(_BasePregaoReader):
    """Base for a trading-session ``.txt`` with a ``01`` header record and ``02`` body rows.

    ``str_source_key``: The parent's creation-time guard also runs for this intermediate base, so
    the attributes it requires get inert placeholders here; _REQUIRED_TEXT_ATTRS rejects a
    subclass keeping one.

    Attributes
    ----------
    str_member : str
        Exact file name of the ``.txt`` inside the (nested) archive.
    list_columns : sequence of str
        Names of the body record's fields, in file order, **including** the record-type field.
    str_header_date_col : str
        Name of the column that carries the header record's date on every row.
    str_header_date_format : str
        :func:`datetime.datetime.strptime` format of the header date (B3 sends ``dd/mm/aaaa``).
    str_header_type : str
        Record type that marks the header (default ``"01"``).
    str_body_type : str
        Record type that marks a row (default ``"02"``).
    int_header_fields : int
        Number of ``;`` fields of the header record (default 2: type and date; a file that also
        names itself in the header declares 3). The date is always the second field.
    """

    str_source_key: str = None  # type: ignore[assignment]
    cls_contract: FileContract = None  # type: ignore[assignment]
    dict_dtypes: dict[str, str] = None  # type: ignore[assignment]
    str_member: str = None  # type: ignore[assignment]
    list_columns: Sequence[str] = None  # type: ignore[assignment]

    str_header_date_col: str = "DATA"
    str_header_date_format: str = "%d/%m/%Y"
    str_header_type: str = "01"
    str_body_type: str = "02"
    int_header_fields: int = 2

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail loudly at subclass creation if a file-specific attribute is missing.

        Parameters
        ----------
        **kwargs : object
            Forwarded to the parent hook.

        Raises
        ------
        NotImplementedError
            If the subclass does not set every attribute in :data:`_REQUIRED_TEXT_ATTRS`.
        """
        super().__init_subclass__(**kwargs)
        list_missing = [s for s in _REQUIRED_TEXT_ATTRS if getattr(cls, s, None) is None]
        if list_missing:
            raise NotImplementedError(
                f"{cls.__name__} must set class attribute(s): {', '.join(list_missing)}"
            )

    def locate_table(self, path_download: Path) -> Path:
        """Extract the nested ``.txt`` and write the headered CSV the base reads.

        The intermediate files go in a sibling directory of the download, so a kept ``path_raw``
        holds the untouched archive beside them.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded outer archive.

        Returns
        -------
        pathlib.Path
            The generated ``.csv``.
        """
        path_txt = super().locate_table(path_download)
        str_text = path_txt.read_text(encoding="utf-8")
        path_csv = path_txt.with_suffix(".csv")
        path_csv.write_text(self._to_csv(str_text), encoding="utf-8")
        return path_csv

    def _to_csv(self, str_text: str) -> str:
        """Split the header record from the rows and render them as a headered CSV.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            ``DATA;<columns…>`` then one line per body record, the date in ISO form. Fields are
            quoted where CSV needs it, so the read returns what the file says.

        Raises
        ------
        ValueError
            If the first line is not a well-formed header record, or a body record has another
            record type or a field count different from :attr:`list_columns`.
        """
        list_lines = lf_lines(str_text)
        str_date = self._header_date(list_lines)
        buf_out = io.StringIO()
        cls_writer = csv.writer(buf_out, delimiter=self.str_csv_sep, lineterminator="\n")
        cls_writer.writerow([self.str_header_date_col, *self.list_columns])
        cls_writer.writerows(
            [str_date, *self._record_fields(str_line, int_line=int_line)]
            for int_line, str_line in enumerate(list_lines[1:], start=2)
        )
        return buf_out.getvalue()

    def _header_date(self, list_lines: list[str]) -> str:
        """Return the ISO date of the header record.

        Parameters
        ----------
        list_lines : list of str
            The non-blank lines.

        Returns
        -------
        str
            The ISO date.

        Raises
        ------
        ValueError
            If the first line is not the header record.
        """
        list_head = list_lines[0].split(self.str_csv_sep) if list_lines else []
        if len(list_head) != self.int_header_fields or list_head[0] != self.str_header_type:
            raise ValueError(
                f"{self.str_member}: first line is not a {self.str_header_type} header"
            )
        return datetime.strptime(list_head[1], self.str_header_date_format).date().isoformat()

    def _record_fields(self, str_line: str, *, int_line: int) -> list[str]:
        """Split a body line. B3's quotes are plain text, so fields are split literally.

        Parameters
        ----------
        str_line : str
            The line.
        int_line : int
            Line number.

        Returns
        -------
        list of str
            The fields.

        Raises
        ------
        ValueError
            If the record type or width is wrong.
        """
        list_fields = str_line.split(self.str_csv_sep)
        if list_fields[0] != self.str_body_type or len(list_fields) != len(self.list_columns):
            raise ValueError(
                f"{self.str_member} line {int_line}: expected a {self.str_body_type} record "
                f"with {len(self.list_columns)} fields, got {len(list_fields)}"
            )
        return list_fields
