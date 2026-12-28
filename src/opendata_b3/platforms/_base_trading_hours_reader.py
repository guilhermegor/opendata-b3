"""Shared lifecycle for the B3 trading-hours pages (``platforms`` section).

Eight static, server-rendered pages under ``/solucoes/plataformas/puma-trading-system/`` publish
the trading hours of every market as HTML tables; twelve of those tables are datasets. They
share one layout family — a header of one to four levels (``rowspan``/``colspan``), one row per
market or contract, and times as ``HH:MM`` text — so one base does the work and a concrete
reader declares only its URL, its table and its columns.

**The page is the contract.** B3 publishes no glossary or file layout for these hours. Each
reader therefore pins the page's own header (:attr:`list_columns`, one expected header path per
column) and fails with :class:`ContractError` when the page's header differs, so a column B3
adds, drops or renames is never silently shifted onto a neighbour. This is also what keeps the
*after-hours (T+1)* and *extended hours (T+0)* columns, which a reader that stopped at the
electronic call used to lose without any error.

Times are **text**, never ``datetime.time``: the pages also hold ``Automático`` and ranges in one
cell (``9:00 às 15:15``), so a time type would be wrong for part of the column. A pure time is
zero-padded to ``HH:MM``; ``-``, ``--`` and the en dash mean "not applicable" and become NA.
Footnote markers (``09:00(1)``) are not part of the value: every marker is collected, per cell,
into the single ``INFERIDO_NOTAS_DE_RODAPE`` column as ``COLUMN:1,2`` entries joined by ``;``.

**Column names are B3's own pt-BR labels**, never translated: the header path (levels joined by
``/``) in UPPER_SNAKE with accents stripped, e.g. ``Negociação normal / Início`` becomes
``NEGOCIACAO_NORMAL_INICIO``. A path the page prints twice takes ``_2`` on its second occurrence.
Every reader fetches the ``pt_br`` page, so the labels are in the source's language.

The pages print no reference date; the provenance ``updated_at`` is when the page was fetched.

``_NOT_APPLICABLE``: "-" (hyphen), "--" and "–" (en dash) all mean "no such window": the pages
mix them (the interest rate table has one "--").

``NOTES_COLUMN``: Not a column of the page: derived from its footnote markers, hence the
INFERIDO_ prefix.
"""

from __future__ import annotations

from collections.abc import Sequence
import itertools
from pathlib import Path
import re

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.html_table import HtmlCell, HtmlTable, parse_html_tables
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    FileContract,
    find_contract_problems,
)
from opendata_b3._internal.utils.typing import type_checker


_DISTRIBUTION_NAME: str = "opendata-b3"
_REQUIRED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "str_url",
    "int_table",
    "int_header_rows",
    "int_key_cols",
    "cls_contract",
    "list_columns",
)
_NOT_APPLICABLE = frozenset({"", "-", "--", "\u2013", "\u2014"})
_SINGLE_DIGIT_TIME = re.compile(r"^\d:\d{2}$")
_HEADER_SEPARATOR = " / "
NOTES_COLUMN = "INFERIDO_NOTAS_DE_RODAPE"


@type_checker
def _header_path(list_header: list[list[HtmlCell]], *, int_col: int) -> str:
    """Join the distinct, consecutive header texts of one column into a path.

    A spanned header repeats in every row it covers, so consecutive equal texts collapse.

    Parameters
    ----------
    list_header : list of list of HtmlCell
        The header rows of the expanded grid.
    int_col : int
        The column index.

    Returns
    -------
    str
        The texts from the top level down, joined by ``" / "``.
    """
    iter_texts = filter(None, (list_row[int_col].str_text for list_row in list_header))
    return _HEADER_SEPARATOR.join(str_text for str_text, _ in itertools.groupby(iter_texts))


@type_checker
def _normalise_time(str_text: str) -> str | None:
    """Turn a cell into its published text, ``None`` when the window does not apply.

    Parameters
    ----------
    str_text : str
        The cell text without footnote markers.

    Returns
    -------
    str or None
        ``HH:MM`` for a single-digit hour, the text unchanged otherwise, ``None`` for a dash.
    """
    if str_text in _NOT_APPLICABLE:
        return None
    return f"0{str_text}" if _SINGLE_DIGIT_TIME.match(str_text) else str_text


class _BaseTradingHoursReader(IngestionReader):
    """Template base for one trading-hours table of a B3 page.

    Attributes
    ----------
    str_source_key : str
        Provenance source key (must be set by the subclass).
    str_url : str
        The page the table lives on (must be set by the subclass).
    int_table : int
        Zero-based position of the table among the page's tables.
    int_header_rows : int
        How many leading rows of the table are header.
    int_key_cols : int
        How many leading columns identify the row (market, or contract and ticker); they stay
        text and are never normalised as times.
    cls_contract : FileContract
        The published columns, ending in ``INFERIDO_NOTAS_DE_RODAPE``.
    list_columns : sequence of tuple of (str, str or None)
        One ``(column name, expected header path)`` pair per table column, in order. A ``None``
        path skips the header check for a column whose label B3 words inconsistently.
    """

    str_source_key: str
    str_url: str
    int_table: int
    int_header_rows: int
    int_key_cols: int
    cls_contract: FileContract
    list_columns: Sequence[tuple[str, str | None]]

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail at class creation when a required attribute is missing.

        Parameters
        ----------
        **kwargs : object
            Forwarded to :meth:`object.__init_subclass__`.

        Raises
        ------
        NotImplementedError
            If the subclass leaves a name of :data:`_REQUIRED_ATTRS` unset.
        """
        super().__init_subclass__(**kwargs)
        list_missing = [str_attr for str_attr in _REQUIRED_ATTRS if not hasattr(cls, str_attr)]
        if list_missing:
            raise NotImplementedError(
                f"{cls.__name__} must set class attribute(s): {', '.join(list_missing)}"
            )

    def __init__(
        self,
        path_raw: Path | None = None,
        *,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        path_raw : pathlib.Path, optional
            Directory in which to **keep** the downloaded page (the bronze layer); ``None``
            uses a temporary directory removed on exit.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule for the download; ``None`` uses the seam's default.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def read(self) -> pd.DataFrame:
        """Download the page and return the table as a typed, provenance-stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per market or contract: time columns as text, then the notes column.

        Raises
        ------
        ContractError
            If the page has no such table, or its header or width differs from the declared
            columns.
        """
        with raw_workspace(self.path_raw) as path_dir:
            path_page = http_downloader.downloader_for(self._cls_retry_policy)(
                self.str_url, path_dest=path_dir / f"{self.str_source_key}_page.html"
            )
            str_html = path_page.read_text(encoding="utf-8")
            df_rows = self._frame_from_html(str_html)
            list_problems = find_contract_problems(df_rows, cls_contract=self.cls_contract)
            if list_problems:
                raise ContractError(list_problems)
            df_typed = apply_dtypes(df_rows, dict_dtypes=dict.fromkeys(df_rows.columns, "str"))
            self._cls_logger.log_message(
                f"{self.str_source_key}: {len(df_typed)} rows read", str_level="info"
            )
            return stamp_provenance(
                df_typed,
                str_url=self.str_url,
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifact(path_page),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    def _select_table(self, str_html: str) -> HtmlTable:
        """Pick this reader's table out of the page.

        Parameters
        ----------
        str_html : str
            The page source.

        Returns
        -------
        HtmlTable
            The declared table.

        Raises
        ------
        ContractError
            If the page has fewer tables than :attr:`int_table` needs.
        """
        list_tables = parse_html_tables(str_html)
        if self.int_table >= len(list_tables):
            raise ContractError(
                [f"page has {len(list_tables)} table(s); table {self.int_table} is missing"]
            )
        return list_tables[self.int_table]

    def _check_header(self, list_grid: list[list[HtmlCell]]) -> None:
        """Compare the page's header with the declared one, column by column.

        Parameters
        ----------
        list_grid : list of list of HtmlCell
            The table's expanded grid.

        Raises
        ------
        ContractError
            If the width differs, or any column's header path differs from the declared one.
        """
        int_width = len(list_grid[0]) if list_grid else 0
        self._require_width(int_width)
        list_header = list_grid[: self.int_header_rows]
        list_paths = [_header_path(list_header, int_col=int_col) for int_col in range(int_width)]
        list_problems = [
            f"column {int_col} ({str_name}): header {list_paths[int_col]!r}, "
            f"expected {str_expected!r}"
            for int_col, (str_name, str_expected) in enumerate(self.list_columns)
            if str_expected is not None and list_paths[int_col] != str_expected
        ]
        if list_problems:
            raise ContractError(list_problems)

    def _require_width(self, int_width: int) -> None:
        """Refuse a table with another number of columns.

        Parameters
        ----------
        int_width : int
            Columns of the table.

        Raises
        ------
        ContractError
            If it differs from the declared ones.
        """
        if int_width != len(self.list_columns):
            raise ContractError(
                [f"table has {int_width} columns; {len(self.list_columns)} are declared"]
            )

    def _frame_from_html(self, str_html: str) -> pd.DataFrame:
        """Build the raw frame: key text, normalised times and the notes column.

        Parameters
        ----------
        str_html : str
            The page source.

        Returns
        -------
        pd.DataFrame
            One row per data row, columns named after :attr:`list_columns` plus the notes column.
        """
        list_grid = self._select_table(str_html).list_rows
        self._check_header(list_grid)
        list_names = [str_name for str_name, _ in self.list_columns]
        list_records = [
            self._record(list_row, list_names=list_names)
            for list_row in list_grid[self.int_header_rows :]
            if any(cell.str_text for cell in list_row)
        ]
        return pd.DataFrame(list_records, columns=[*list_names, NOTES_COLUMN], dtype=object)

    def _record(self, list_row: list[HtmlCell], *, list_names: list[str]) -> dict[str, str | None]:
        """Turn one table row into a record, with its footnotes in the notes column.

        Parameters
        ----------
        list_row : list of HtmlCell
            The row.
        list_names : list of str
            Column names.

        Returns
        -------
        dict of {str: str or None}
            Column to value.
        """
        dict_record: dict[str, str | None] = {
            str_name: self._cell_value(cell.str_text, int_col=int_col)
            for int_col, (str_name, cell) in enumerate(zip(list_names, list_row, strict=True))
        }
        list_notes = [
            f"{str_name}:{','.join(cell.tuple_notes)}"
            for str_name, cell in zip(list_names, list_row, strict=True)
            if cell.tuple_notes
        ]
        dict_record[NOTES_COLUMN] = ";".join(list_notes) or None
        return dict_record

    def _cell_value(self, str_text: str, *, int_col: int) -> str | None:
        """Keep a key column as text and read any other as a time.

        Parameters
        ----------
        str_text : str
            The cell.
        int_col : int
            Its column.

        Returns
        -------
        str or None
            The value.
        """
        return str_text or None if int_col < self.int_key_cols else _normalise_time(str_text)
