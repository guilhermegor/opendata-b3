"""Shared lifecycle for the Pesquisa por Pregão ``.txt`` files whose lines end in a ``;``.

Some trading-session files (``LD`` daily liquidity limits) arrive as a ZIP holding another ZIP,
which holds one ``;``-delimited ``.txt`` with **no column header**. Its first line is a bare date
(``04/12/2026``) and every other line is a record whose fields are named only in B3's layout. Each
record ends in a ``;`` — a **terminator**, not a column: ``BVMF;8;409606;DI1F27;1066300;`` has five
fields.

:class:`_BasePregaoTerminatedTextReader` strips that terminator, checks the field count, and writes
a ``.csv`` whose first line is the declared column names and whose rows carry the first line's date
as a leading column; the inherited ``_BasePregaoReader.read`` then reads it unchanged. It is a
sibling of ``_BasePregaoTextReader`` (``01``/``02`` record types, no terminator) rather than a
change to it, so the readers already built on that base are untouched.

The ``.txt`` is decoded as strict UTF-8: a stray Latin-1 byte should fail loudly, not be misread.
"""

from __future__ import annotations

from collections.abc import Sequence
import csv
from datetime import datetime
import io
from pathlib import Path

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.zip_extractor import extract_all, find_member
from opendata_b3.search_trading_session._base_pregao_reader import _BasePregaoReader


_REQUIRED_TERMINATED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "cls_contract",
    "dict_dtypes",
    "str_member",
    "list_columns",
)


class _BasePregaoTerminatedTextReader(_BasePregaoReader):
    """Base for a trading-session ``.txt`` with a bare-date first line and ``;``-terminated rows.

    Attributes
    ----------
    str_member : str
        Exact file name of the ``.txt`` inside the (nested) archive.
    list_columns : sequence of str
        Names of the record's fields, in file order, **excluding** the trailing terminator.
    str_header_date_col : str
        Name of the column that carries the first line's date on every row.
    str_header_date_format : str
        :func:`datetime.datetime.strptime` format of the first line (B3 sends ``dd/mm/aaaa``).
    """

    # The parent's creation-time guard also runs for this intermediate base, so the attributes it
    # requires get inert placeholders here; _REQUIRED_TERMINATED_ATTRS rejects a subclass keeping
    # one.
    str_source_key: str = None  # type: ignore[assignment]
    cls_contract: FileContract = None  # type: ignore[assignment]
    dict_dtypes: dict[str, str] = None  # type: ignore[assignment]
    str_member: str = None  # type: ignore[assignment]
    list_columns: Sequence[str] = None  # type: ignore[assignment]

    str_header_date_col: str = "FILE_DATE"
    str_header_date_format: str = "%d/%m/%Y"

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
        path_dir = path_download.parent / f"{path_download.name}_extracted"
        list_paths = extract_all(path_download, path_dir)
        for path_inner in [p for p in list_paths if p.suffix.lower() == ".zip"]:
            list_paths += extract_all(path_inner, path_dir / path_inner.stem)
        path_txt = find_member(list_paths, self.str_member)
        str_text = path_txt.read_text(encoding="utf-8")
        path_csv = path_txt.with_suffix(".csv")
        path_csv.write_text(self._to_csv(str_text), encoding="utf-8")
        return path_csv

    def _to_csv(self, str_text: str) -> str:
        """Drop the terminator from each record and render a headered CSV.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            ``FILE_DATE;<columns…>`` then one line per record, the date in ISO form.

        Raises
        ------
        ValueError
            If the first line is not a date, a record does not end in the ``;`` terminator, a
            record has a value after the last documented field, or a record has fewer fields
            than :attr:`list_columns`.
        """
        sep = self.str_csv_sep
        # Only LF ends a record: str.splitlines() would also cut on \x85,   and \x1c.
        list_lines = [s.removesuffix("\r") for s in str_text.split("\n")]
        list_lines = [s for s in list_lines if s.strip()]
        if not list_lines:
            raise ValueError(f"{self.str_member}: empty file")
        try:
            str_date = (
                datetime.strptime(list_lines[0], self.str_header_date_format).date().isoformat()
            )
        except ValueError as err:
            raise ValueError(f"{self.str_member}: first line is not a date") from err
        int_cols = len(self.list_columns)
        buf_out = io.StringIO()
        cls_writer = csv.writer(buf_out, delimiter=sep, lineterminator="\n")
        cls_writer.writerow([self.str_header_date_col, *self.list_columns])
        for int_line, str_line in enumerate(list_lines[1:], start=2):
            list_fields = str_line.split(sep)
            if len(list_fields) > int_cols + 1 or (
                len(list_fields) == int_cols + 1 and list_fields[-1] != ""
            ):
                raise ValueError(
                    f"{self.str_member} line {int_line}: value after the last documented "
                    f"field ({len(list_fields)} parts, layout has {int_cols} fields)"
                )
            if list_fields[-1] != "":
                raise ValueError(f"{self.str_member} line {int_line}: no {sep!r} terminator")
            list_fields.pop()
            if len(list_fields) < int_cols:
                raise ValueError(
                    f"{self.str_member} line {int_line}: {len(list_fields)} fields, "
                    f"layout has {int_cols}"
                )
            cls_writer.writerow([str_date, *list_fields])
        return buf_out.getvalue()
