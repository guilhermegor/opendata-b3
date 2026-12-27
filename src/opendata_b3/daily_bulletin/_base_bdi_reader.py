"""Shared ingestion lifecycle for the Boletim Diário do Pregão (BDI) datasets.

38 of the 39 BDI datasets are served by **one paginated JSON API**::

    https://arquivos.b3.com.br/bdi/table/<Endpoint>/<start>/<end>/<page>/<pageSize>

whose payload is a single ``table`` object::

    {"table": {"columns": [{"name": "TckrSymb"}, …],
               "values":  [[…], [—]]}}          # positional rows; [] ⇒ past the last page

Some tables are a **tree**: the root has no rows and each node of ``children`` is a table of
its own (one per index, say). Such a reader declares :attr:`tuple_child_cols`, one column name
per level of nesting, and gets one frame whose leading columns say which child each row came from.
This lives here rather than in a second base because only the payload-to-frame step differs.

So a BDI reader is **not** a file reader: there is no filename in the path, no extension to
dispatch a parser on, and the rows arrive as positional arrays that only mean something once
zipped against ``columns``. :class:`_BaseBdiReader` factors that
**paginate → persist → assemble → validate → type → stamp** lifecycle into one place; a concrete
reader supplies only :attr:`str_endpoint`, its :class:`FileContract`, and its dtypes.

(The 39th, ``b3_bdi_stocks_trade_by_trade``, serves a CSV from ``drp.b3.com.br`` and implements
the port directly rather than bending a hook onto this class.)

Pagination is **declared, never assumed**
-----------------------------------------
``…/<page>/<pageSize>`` looks uniformly paginated. It is not, and guessing corrupts data:

- Most datasets were assumed single-page, hence :attr:`int_max_pages` defaults to ``1``. That
  assumption was **not** checked for every endpoint and was wrong for at least two:
  ``BTBLendingOpenPosition`` (2 974 rows over three pages on 2026-12-04) and ``BTBLoanBalance``
  (4 757 rows over five). A paginated dataset sets ``int_max_pages = None`` to read until
  exhaustion. A single-page reader that receives a completely full page raises, since the table
  may continue and a partial table must never pass for a whole one.
- A paginated dataset also needs a **sort** (:attr:`str_sort`): B3 sorts by ticker only, so
  rows tied on it shift between requests and a page boundary can repeat one row and lose another.
- Some endpoints (three were reported) are actively hostile: the endpoint **echoes the same
  rows for every page number**. A
  naive "loop until ``values`` is empty" would append those rows once per page up to the
  ceiling, silently multiplying the dataset — a corruption no contract check would catch,
  because every row is individually valid.

So an unbounded read additionally compares each page's digest against the previous page's and
stops on the first repeat. Declaring the mode is the primary guard; the digest check is the
backstop for an endpoint that starts echoing after a reader was written.

Each page is still **downloaded to a file** rather than held in memory, so the untouched JSON
response lands in the workspace and — when ``path_raw`` is set — survives as the datalake's
bronze record. A contract break is then replayable against the exact bytes that caused it.

This base is deliberately **section-local**, not a library-wide base. It implements the thin
:class:`~opendata_b3._internal.config.ports.ingestion_reader.IngestionReader` port like any other
adapter; the file-download families (Pesquisa por Pregão) have their own base.

It is a **library** base, not a service base:

- :meth:`read` **returns** a typed :class:`pandas.DataFrame`; it performs **no database
  insertion**. A distributable library has no runtime database — the consumer decides
  persistence.
- It imports **no** headless browser and **no** PDF engine: plain HTTP + JSON over the existing
  ``_internal`` seams.
- Logging is an **injected** :class:`LogEmitter` (stdlib default), never a hard-imported backend.

Numbers are never binary floats
------------------------------
The payload is parsed with ``parse_float=Decimal``. Python's default would turn
``1984223115.42`` into a float holding ``1984223115.4200000762939453125`` — the source's exact
value destroyed **before** any dtype could be applied, irreversibly and silently. Any column
whose fractional part carries meaning is declared in :attr:`list_decimal_cols` and kept exact;
no precision is *chosen* here, since that is a downstream decision this layer cannot make.

A concrete BDI reader is tiny::

    class BdiStocksSummaryReader(_BaseBdiReader):
        str_source_key = "bdi_stocks_summary"
        str_endpoint = "DailyAverageStocks"
        cls_contract = BDI_STOCKS_SUMMARY   # from _internal.config.contracts
        dict_dtypes = {"TCKR_SYMB": "str", "NMBR_TRADES_DAY": "Int64"}
        list_decimal_cols = ("VLM_TRADED_DAY",)
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from typing import TypedDict

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    hash_artifacts,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    FileContract,
    find_contract_problems,
)
from opendata_b3._internal.utils.text import pascal_to_upper_snake
from opendata_b3._internal.utils.typing import TypeChecker, type_checker


# Root every BDI dataset serves from. Declared once for the whole section so a reader names only
# its endpoint — if B3 moves the bulletin, one line changes.
BDI_TABLE_BASE: str = "https://arquivos.b3.com.br/bdi/table"

# The bulletin's service answers **405 Method Not Allowed** to a GET: it is a POST API whose query
# travels entirely in the URL path, so the body is an empty JSON object. Measured against
# `EconomicIndicators` and `DailyAverageStocks` — a bare POST with these two lines returns 200 with
# no cookie, no browser user-agent and no `origin` header, so this is the method, not a bot check.
_REQUEST_PAYLOAD: bytes = b"{}"
_REQUEST_CONTENT_TYPE: str = "application/json"

# Distribution name (hyphenated) for importlib.metadata — NOT the import package name.
_DISTRIBUTION_NAME: str = "opendata-b3"
# Class attributes every concrete reader must define; checked at subclass-creation time so a
# reader that forgets one fails loudly when the class is imported, not deep inside read().
_REQUIRED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "str_endpoint",
    "cls_contract",
    "dict_dtypes",
)
# B3 caps a page at 1 000 rows; a hard ceiling on pages stops a malformed response (one that
# never returns an empty `values`) from looping forever against a live endpoint.
_DEFAULT_PAGE_SIZE: int = 1_000
_MAX_PAGES: int = 500


class _Table(TypedDict, total=False):
    """The keys read from a ``table`` object of the payload, or from one of its ``children``."""

    friendlyName: str
    columns: list[dict[str, object]]
    values: list[object]
    children: list[_Table]


@type_checker
def _require_empty_tail(list_row: list[object], *, int_cols: int) -> None:
    """Refuse a row whose values beyond the named columns are not all empty.

    Parameters
    ----------
    list_row : list
        The row.
    int_cols : int
        Number of named columns.

    Raises
    ------
    ValueError
        If the unnamed tail holds a value.
    """
    list_tail = list_row[int_cols:]
    if any(obj_extra is not None for obj_extra in list_tail):
        raise ValueError(
            f"row carries {len(list_row)} values for {int_cols} named columns, and the "
            f"unnamed tail is not empty: {list_tail!r}"
        )


@type_checker
def _trim_row(list_row: object, *, int_cols: int) -> object:
    """Cut one row to the named columns.

    Parameters
    ----------
    list_row : object
        The row as parsed.
    int_cols : int
        Number of named columns.

    Returns
    -------
    object
        The row, cut when it is a longer list.
    """
    if not isinstance(list_row, list) or len(list_row) <= int_cols:
        return list_row
    _require_empty_tail(list_row, int_cols=int_cols)
    return list_row[:int_cols]


@type_checker
def _trim_unnamed_tail(list_values: list[object], *, int_cols: int) -> list[object]:
    """Drop trailing row positions the header does not name, refusing to drop a real value.

    Some bulletin tables send rows **wider than their own header**: ``DailyAverageStocks``
    declares four columns and ships five positions per row, the fifth always ``null``, while
    ``EconomicIndicators`` matches exactly. Since the payload is positional, the surplus cannot
    be named — but discarding it blindly is how a source column silently stops arriving, so
    anything other than an empty tail is an error rather than a trim.

    Parameters
    ----------
    list_values : list of object
        The page's rows, each a positional list.
    int_cols : int
        How many columns the header names.

    Returns
    -------
    list of object
        The rows, each truncated to ``int_cols`` positions.

    Raises
    ------
    ValueError
        If a trimmed position holds anything but ``None`` — a value with no column name.
    """
    return [_trim_row(list_row, int_cols=int_cols) for list_row in list_values]


@type_checker
def _read_table_text(path_page: Path) -> str:
    """Return the Portuguese texts a page's table carries, joined.

    Parameters
    ----------
    path_page : pathlib.Path
        The downloaded page.

    Returns
    -------
    str
        The texts.
    """
    dict_payload = json.loads(path_page.read_text(encoding="utf-8"), parse_float=Decimal)
    return " ".join(
        str(dict_text.get("textPt")) for dict_text in dict_payload["table"].get("texts") or []
    )


@type_checker
def _concat_non_empty(list_frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Stack the frames that have rows.

    Parameters
    ----------
    list_frames : list of pandas.DataFrame
        The frames.

    Returns
    -------
    pandas.DataFrame
        The stack, or an empty frame when none has rows.
    """
    list_full = [df for df in list_frames if not df.empty]
    return pd.concat(list_full, ignore_index=True) if list_full else pd.DataFrame()


@dataclass(frozen=True)
class _Page(metaclass=TypeChecker):
    """One downloaded BDI page: its file, source URL, parsed rows, and content digest.

    The value :meth:`_BaseBdiReader._read_page` returns and :meth:`_BaseBdiReader.read`
    generalises over — grouping the four facts of a single page so the pagination loop reads as
    orchestration rather than plumbing.
    """

    path_file: Path
    str_url: str
    df_rows: pd.DataFrame
    str_digest: str


class _BaseBdiReader(IngestionReader):
    """Template-method base for a Boletim Diário (BDI) paginated-JSON reader.

    Subclasses set the four required class attributes (:attr:`str_source_key`,
    :attr:`str_endpoint`, :attr:`cls_contract`, :attr:`dict_dtypes`). Everything else —
    pagination, raw-page retention, column mapping, contract enforcement, dtype coercion,
    provenance stamping — is inherited.

    Attributes
    ----------
    str_source_key : str
        Source key routed into provenance (must be set by the subclass).
    str_endpoint : str
        The API endpoint segment, e.g. ``"DailyAverageStocks"`` (must be set by the subclass).
    cls_contract : FileContract
        The contract the assembled table must satisfy (must be set by the subclass).
    dict_dtypes : dict of {str: str}
        Column→dtype mapping enforced via ``apply_dtypes`` (must be set by the subclass).
    list_date_cols : sequence of str or None
        Columns coerced to ``datetime.date`` (default ``None``).
    list_decimal_cols : sequence of str or None
        Columns coerced to exact :class:`decimal.Decimal` (default ``None``). Every number
        whose fractional part carries meaning belongs here — money, volumes, rates, quantities
        — never a binary float dtype in :attr:`dict_dtypes`.
    int_page_size : int
        Rows requested per page (default 1 000, B3's cap).
    int_max_pages : int or None
        How many pages this dataset actually has: ``1`` (the default, and correct for most BDI
        datasets), an explicit count, or ``None`` to read until the source is exhausted. Get
        this wrong towards ``None`` on an echoing endpoint and the dataset multiplies; get it
        wrong towards ``1`` on a paginated one and rows are silently dropped — so set it from
        the source's observed behaviour, never from the URL shape.
    tuple_child_cols : tuple of str
        For a table whose rows sit in nested ``children``: one published column name per level,
        holding that child's ``friendlyName``. Empty (default) reads the root's own rows. Every
        leaf must send the same header; an empty leaf contributes no rows. A reader that needs
        only some of the leaves overrides :meth:`_list_leaves`.
    str_sort : str or None
        B3 field names to sort by, comma-separated (``"TckrSymb,Market"``), sent as
        ``?sort=…`` after the page size. ``None`` (default) leaves the URL unchanged. B3 sorts
        by ticker alone unless told otherwise, so rows tied on the ticker change order between
        requests and a paginated read can repeat one row and lose another at a page boundary;
        a paginated reader declares a sort that is unique per row.
    dict_field_renames : dict of {str: str} or None
        API field name → published column name, for the fields where the endpoint's own name
        would publish the wrong meaning. Empty by default, because a rename is a liability: it
        breaks the otherwise mechanical trace from a column back to the payload, so it must be
        justified against the dataset's glossary, never used for taste. The mapping is applied
        to the API's PascalCase names **before** the ``UPPER_SNAKE_CASE`` conversion, so a
        reader declares ``{"Symb": "TckrSymb"}``, not the converted form.
    """

    # Required — declared as bare annotations so an unset subclass raises AttributeError; the
    # __init_subclass__ guard turns that into a clear error at class-definition time instead.
    str_source_key: str
    str_endpoint: str
    cls_contract: FileContract
    dict_dtypes: dict[str, str]

    # Optional knobs with sensible defaults; a subclass overrides only what differs.
    list_date_cols: Sequence[str] | None = None
    # Columns coerced to exact Decimal — any number whose fractional part carries meaning.
    list_decimal_cols: Sequence[str] | None = None
    int_page_size: int = _DEFAULT_PAGE_SIZE
    # Pagination is DECLARED, never assumed — see the module docstring. One page by default,
    # which is what 32 of the 38 BDI datasets serve; a genuinely paginated dataset sets None.
    int_max_pages: int | None = 1
    # Column per level of nested ``children``; empty means the rows are at the root.
    tuple_child_cols: tuple[str, ...] = ()
    # Sort sent to B3 as ?sort=; see the class docstring for why a paginated reader needs one.
    str_sort: str | None = None
    # Renames are the exception, not a styling layer — see the class docstring.
    dict_field_renames: dict[str, str] | None = None

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail loudly at subclass creation if a required class attribute is missing.

        Parameters
        ----------
        **kwargs : object
            Forwarded to :meth:`object.__init_subclass__`.

        Raises
        ------
        NotImplementedError
            If the subclass does not set every attribute in :data:`_REQUIRED_ATTRS`.
        """
        super().__init_subclass__(**kwargs)
        list_missing = [str_attr for str_attr in _REQUIRED_ATTRS if not hasattr(cls, str_attr)]
        if list_missing:
            raise NotImplementedError(
                f"{cls.__name__} must set class attribute(s): {', '.join(list_missing)}"
            )

    def __init__(
        self,
        date_ref: date,
        *,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        date_ref : datetime.date
            Trading session to read. **Required, with no default**: the BDI endpoint is
            date-addressed, so there is no such thing as a date-less read. Defaulting to
            "the last business day" was rejected deliberately — it would silently read a
            *different* session than the caller meant whenever the guess is wrong (holidays,
            a late publication, a backfill), and a wrong session is far worse than a
            `TypeError` at construction. A caller wanting the previous business day computes
            it and passes it.
        path_raw : pathlib.Path, optional
            Directory in which to **keep** each downloaded raw JSON page (the datalake's
            bronze layer). ``None`` (default) uses a temporary directory removed on exit.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        """
        self.date_ref = date_ref
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()

    def build_url(self, int_page: int) -> str:
        """Return the API URL for one page of this dataset's table.

        The BDI endpoint takes an inclusive start/end date pair; a single-session read passes
        the same date twice. A reader whose dataset spans a range overrides this.

        Parameters
        ----------
        int_page : int
            The 1-indexed page to request.

        Returns
        -------
        str
            The fully-formed endpoint URL for that page.
        """
        str_day = f"{self.date_ref:%Y-%m-%d}"
        str_url = (
            f"{BDI_TABLE_BASE}/{self.str_endpoint}/{str_day}/{str_day}"
            f"/{int_page}/{self.int_page_size}"
        )
        return f"{str_url}?sort={self.str_sort}" if self.str_sort else str_url

    def read(self) -> pd.DataFrame:
        """Read the endpoint into one typed, provenance-stamped DataFrame.

        Orchestrates two phases inside the raw workspace: :meth:`_paginate` loops
        :meth:`_read_page` to collect the result's pages, then :meth:`_finalize` validates,
        types, and stamps the assembled frame **once**.

        Returns
        -------
        pd.DataFrame
            The typed, contract-validated, provenance-stamped rows.

        Raises
        ------
        ContractError
            If the assembled table violates :attr:`cls_contract` (raised by :meth:`_finalize`).
        """
        with raw_workspace(self.path_raw) as path_dir:
            list_frames, list_pages, str_first_url = self._paginate(path_dir)
            return self._finalize(list_frames, list_pages=list_pages, str_first_url=str_first_url)

    def _paginate(self, path_dir: Path) -> tuple[list[pd.DataFrame], list[Path], str]:
        """Loop :meth:`_read_page` in page order until the source is exhausted (or echoes).

        Stops at the first empty page, the first echoed page (see :meth:`_is_echoed_page`), or
        the declared page ceiling — whichever comes first.

        Parameters
        ----------
        path_dir : pathlib.Path
            Directory each raw JSON page is downloaded into.

        Returns
        -------
        tuple of (list of pandas.DataFrame, list of pathlib.Path, str)
            The row-bearing page frames, every downloaded page path (for hashing — the
            terminating empty page included, since it is as much a part of what the source said
            as the pages carrying rows), and the first page's URL (for provenance).
        """
        list_frames: list[pd.DataFrame] = []
        list_pages: list[Path] = []
        str_first_url = ""
        str_prev_digest = ""
        int_ceiling = self.int_max_pages if self.int_max_pages is not None else _MAX_PAGES
        int_page = 0
        bool_more = True

        while bool_more and int_page < int_ceiling:
            int_page += 1
            cls_page = self._read_page(int_page, path_dir=path_dir)
            list_pages.append(cls_page.path_file)
            str_first_url = str_first_url or cls_page.str_url
            bool_more = self._keep_page(
                cls_page,
                str_prev_digest=str_prev_digest,
                int_page=int_page,
                list_frames=list_frames,
            )
            str_prev_digest = cls_page.str_digest
        self._warn_at_ceiling(bool_more)
        return list_frames, list_pages, str_first_url

    def _keep_page(
        self,
        cls_page: _Page,
        *,
        str_prev_digest: str,
        int_page: int,
        list_frames: list[pd.DataFrame],
    ) -> bool:
        """Collect a page's rows, unless it ends the run by echoing or by being empty.

        Parameters
        ----------
        cls_page : _Page
            The page read.
        str_prev_digest : str
            Digest of the page before.
        int_page : int
            The page number.
        list_frames : list of pandas.DataFrame
            Where the rows are collected.

        Returns
        -------
        bool
            Whether to ask for the next page.
        """
        if self._is_echoed_page(cls_page, str_prev_digest=str_prev_digest, int_page=int_page):
            return False
        return self._keep_rows(cls_page, int_page=int_page, list_frames=list_frames)

    def _keep_rows(
        self, cls_page: _Page, *, int_page: int, list_frames: list[pd.DataFrame]
    ) -> bool:
        """Collect a new page's rows.

        Parameters
        ----------
        cls_page : _Page
            The page read.
        int_page : int
            The page number.
        list_frames : list of pandas.DataFrame
            Where the rows are collected.

        Returns
        -------
        bool
            ``False`` for a page without rows.
        """
        if cls_page.df_rows.empty:
            return False
        self._cls_logger.log_message(
            f"{self.str_source_key}: page {int_page} fetched ({len(cls_page.df_rows)} rows)",
            str_level="info",
        )
        list_frames.append(cls_page.df_rows)
        return True

    def _warn_at_ceiling(self, bool_more: bool) -> None:
        """Warn when the default page ceiling cut the run short.

        Parameters
        ----------
        bool_more : bool
            Whether more pages were still expected when the loop stopped.
        """
        if bool_more and self.int_max_pages is None:
            self._cls_logger.log_message(
                f"{self.str_source_key}: stopped at the {_MAX_PAGES}-page ceiling",
                str_level="warning",
            )

    def _finalize(
        self,
        list_frames: list[pd.DataFrame],
        *,
        list_pages: list[Path],
        str_first_url: str,
    ) -> pd.DataFrame:
        """Assemble the pages, enforce the contract, apply dtypes, and stamp provenance.

        Runs **once** on the whole result, never per page: the contract validates the assembled
        table, ``apply_dtypes`` coerces it, and provenance is stamped against the **first** page's
        URL and the content hash of **every** page — so a source change on any later page is
        caught, not just the first.

        Parameters
        ----------
        list_frames : list of pandas.DataFrame
            The row-bearing page frames (empty when the endpoint returned no rows).
        list_pages : list of pathlib.Path
            Every downloaded page, hashed together into the provenance fingerprint.
        str_first_url : str
            The first page's URL, recorded as the row's source URL.

        Returns
        -------
        pd.DataFrame
            The typed, contract-validated, provenance-stamped rows.

        Raises
        ------
        ContractError
            If the assembled table violates :attr:`cls_contract`.
        """
        df_all = (
            pd.concat(list_frames, ignore_index=True)
            if list_frames
            else pd.DataFrame(columns=list(self.cls_contract.tuple_required))
        )
        list_problems = find_contract_problems(df_all, cls_contract=self.cls_contract)
        if list_problems:
            raise ContractError(list_problems)

        df_typed = apply_dtypes(
            df_all,
            dict_dtypes=self.dict_dtypes,
            list_date_cols=self.list_date_cols,
            list_decimal_cols=self.list_decimal_cols,
        )
        return stamp_provenance(
            df_typed,
            str_url=str_first_url,
            cls_contract=self.cls_contract,
            str_content_hash=hash_artifacts(list_pages),
            str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
        )

    def _is_echoed_page(self, cls_page: _Page, *, str_prev_digest: str, int_page: int) -> bool:
        """Return whether this page byte-for-byte repeats the previous one, logging if so.

        Some BDI endpoints ignore the page number and **echo the same rows for every page**. A
        naive "loop until ``values`` is empty" would append those rows once per page up to the
        ceiling, silently multiplying the dataset — a corruption no contract check would catch,
        since every row is individually valid. Comparing the untouched-bytes digest to the
        previous page's catches it on the **first** repeat, before any duplicate row reaches the
        frame.

        Parameters
        ----------
        cls_page : _Page
            The page just read.
        str_prev_digest : str
            Content digest of the previous page (``""`` before the first page).
        int_page : int
            The 1-indexed page number, for the log message.

        Returns
        -------
        bool
            ``True`` when the page repeats its predecessor (the caller must stop paginating).
        """
        if cls_page.str_digest != str_prev_digest:
            return False
        self._cls_logger.log_message(
            f"{self.str_source_key}: page {int_page} repeats page {int_page - 1} — "
            "endpoint is not paginated; stopping",
            str_level="warning",
        )
        return True

    def _read_page(self, int_page: int, *, path_dir: Path) -> _Page:
        """Download and parse a single page of this dataset's table — the atomic read unit.

        Fetches exactly one page to a file in ``path_dir`` (kept when :attr:`path_raw` is set),
        fingerprints the untouched bytes, and maps the positional ``values`` onto their column
        names. It applies **no** contract and **no** dtypes — those run once, in :meth:`read`, on
        the assembled frame.

        Parameters
        ----------
        int_page : int
            The 1-indexed page to fetch.
        path_dir : pathlib.Path
            Directory the raw JSON page is downloaded into.

        Returns
        -------
        _Page
            The page's file path, source URL, parsed rows, and content digest.
        """
        str_url = self.build_url(int_page)
        path_page = http_downloader.download_file(
            str_url,
            path_dest=path_dir
            / f"{self.str_source_key}_{self.date_ref:%Y-%m-%d}_page_{int_page:04d}.json",
            bytes_payload=_REQUEST_PAYLOAD,
            str_content_type=_REQUEST_CONTENT_TYPE,
        )
        return _Page(
            path_file=path_page,
            str_url=str_url,
            df_rows=self._frame_from_payload(path_page),
            str_digest=hash_artifact(path_page),
        )

    def _frame_from_payload(self, path_page: Path) -> pd.DataFrame:
        """Build a named DataFrame from one downloaded JSON page.

        ``values`` arrives as positional arrays, so the column names in ``columns`` are what
        give them meaning — zipped by index, never by guessing. An empty ``values`` means the
        page is past the end of the result set and yields an empty frame.

        Numbers are parsed as ``Decimal``: left to its default, ``json`` turns a traded volume into
        a binary float that already holds a slightly different number, so the source's exact value
        is gone before any dtype can be applied.

        Parameters
        ----------
        path_page : pathlib.Path
            The downloaded JSON page.

        Returns
        -------
        pd.DataFrame
            The page's rows under ``UPPER_SNAKE_CASE`` column names, or an empty frame.

        Raises
        ------
        ValueError
            When a row carries a **value** in a position no column names — that would be source
            data silently thrown away, so it fails instead of guessing a name for it. Also when a
            single-page table comes back full, or, for a table read from ``children``, when the
            leaves send different headers.
        """
        dict_payload: dict[str, _Table] = json.loads(
            path_page.read_text(encoding="utf-8"), parse_float=Decimal
        )
        dict_table: _Table = dict_payload.get("table") or {}
        if not self.tuple_child_cols:
            return self._frame_from_node(dict_table)
        return self._frame_from_tree(dict_table)

    def _frame_from_tree(self, dict_table: _Table) -> pd.DataFrame:
        """Stack the leaf tables of a tree, each with the labels that lead to it.

        Parameters
        ----------
        dict_table : dict
            The root table.

        Returns
        -------
        pandas.DataFrame
            The stacked rows.
        """
        list_leaves = self._list_leaves(dict_table)
        self._require_same_headers(list_leaves)
        return _concat_non_empty(
            [self._frame_from_leaf(dict_leaf, tuple_path=path) for path, dict_leaf in list_leaves]
        )

    def _require_same_headers(self, list_leaves: list[tuple[tuple[str, ...], _Table]]) -> None:
        """Refuse leaves that name different columns.

        Parameters
        ----------
        list_leaves : list of tuple
            Path and table of each leaf.

        Raises
        ------
        ValueError
            If two headers differ.
        """
        set_headers = {
            tuple(str(dict_col["name"]).strip() for dict_col in dict_leaf["columns"])
            for _, dict_leaf in list_leaves
            if dict_leaf.get("columns")
        }
        if len(set_headers) > 1:
            raise ValueError(
                f"{self.str_source_key}: children send different headers: {sorted(set_headers)}"
            )

    def _frame_from_leaf(self, dict_leaf: _Table, *, tuple_path: tuple[str, ...]) -> pd.DataFrame:
        """Build one leaf's frame, with a column per tree level in front.

        Parameters
        ----------
        dict_leaf : dict
            The leaf table.
        tuple_path : tuple of str
            The labels leading to it.

        Returns
        -------
        pandas.DataFrame
            The rows; an empty leaf gets no label column.
        """
        df_leaf = self._frame_from_node(dict_leaf)
        if df_leaf.empty:
            return df_leaf
        self._insert_labels(df_leaf, tuple_path=tuple_path)
        return df_leaf

    def _insert_labels(self, df_leaf: pd.DataFrame, *, tuple_path: tuple[str, ...]) -> None:
        """Put one column per tree level in front of a leaf's rows.

        Parameters
        ----------
        df_leaf : pandas.DataFrame
            The leaf's rows, updated in place.
        tuple_path : tuple of str
            The labels leading to the leaf.
        """
        for int_level, (str_col, str_value) in enumerate(
            zip(self.tuple_child_cols, tuple_path, strict=True)
        ):
            df_leaf.insert(int_level, str_col, str_value)

    def _list_leaves(
        self, dict_node: _Table, *, tuple_path: tuple[str, ...] = ()
    ) -> list[tuple[tuple[str, ...], _Table]]:
        """List the leaf tables of a nested table, each with the names of the children above it.

        Parameters
        ----------
        dict_node : _Table
            The ``table`` object, or one of its descendants.
        tuple_path : tuple of str, optional
            ``friendlyName`` of every child walked to reach ``dict_node``.

        Returns
        -------
        list[tuple[tuple[str, ...], _Table]]
            ``(path, leaf)`` pairs, the path holding one name per :attr:`tuple_child_cols`.

        Raises
        ------
        ValueError
            When the tree is deeper or shallower than :attr:`tuple_child_cols` declares, a node
            above the leaf level carries rows of its own, a leaf has no ``values``, or siblings
            have a blank or repeated name: rows would be dropped or mislabelled in silence.
        """
        list_children = dict_node.get("children") or []
        if len(tuple_path) == len(self.tuple_child_cols):
            self._require_leaf(dict_node, tuple_path=tuple_path, list_children=list_children)
            return [(tuple_path, dict_node)]
        list_names = self._child_names(
            dict_node, tuple_path=tuple_path, list_children=list_children
        )
        return [
            tuple_leaf
            for str_name, dict_child in zip(list_names, list_children, strict=True)
            for tuple_leaf in self._list_leaves(dict_child, tuple_path=(*tuple_path, str_name))
        ]

    def _require_leaf(
        self, dict_node: _Table, *, tuple_path: tuple[str, ...], list_children: list[_Table]
    ) -> None:
        """Refuse a node at leaf depth that has children or no values list.

        Parameters
        ----------
        dict_node : dict
            The node.
        tuple_path : tuple of str
            The labels leading to it.
        list_children : list of dict
            Its children.
        """
        self._require_no_children(list_children, tuple_path=tuple_path)
        self._require_values(dict_node, tuple_path=tuple_path)

    def _require_no_children(
        self, list_children: list[_Table], *, tuple_path: tuple[str, ...]
    ) -> None:
        """Refuse an undeclared tree level.

        Parameters
        ----------
        list_children : list of dict
            The leaf's children.
        tuple_path : tuple of str
            The labels leading to it.

        Raises
        ------
        ValueError
            If there are any.
        """
        if list_children:
            raise ValueError(f"{self.str_source_key}: {tuple_path} has undeclared children")

    def _require_values(self, dict_node: _Table, *, tuple_path: tuple[str, ...]) -> None:
        """Refuse a leaf without a values list.

        Parameters
        ----------
        dict_node : dict
            The leaf.
        tuple_path : tuple of str
            The labels leading to it.

        Raises
        ------
        ValueError
            If it has none.
        """
        if "values" not in dict_node:
            raise ValueError(f"{self.str_source_key}: {tuple_path} has no values list")

    def _child_names(
        self, dict_node: _Table, *, tuple_path: tuple[str, ...], list_children: list[_Table]
    ) -> list[str]:
        """Return the labels of an inner node's children, after checking the node.

        A day without a session keeps the whole tree, only without rows, so no children means
        that the payload changed and not that there is no data.

        Parameters
        ----------
        dict_node : dict
            The node.
        tuple_path : tuple of str
            The labels leading to it.
        list_children : list of dict
            Its children.

        Returns
        -------
        list of str
            One distinct, non-blank label per child.
        """
        self._require_no_rows(dict_node, tuple_path=tuple_path)
        self._require_children(list_children, tuple_path=tuple_path)
        list_names = [
            (dict_child.get("friendlyName") or "").strip() for dict_child in list_children
        ]
        self._require_named(list_names)
        self._require_distinct(list_names)
        return list_names

    def _require_no_rows(self, dict_node: _Table, *, tuple_path: tuple[str, ...]) -> None:
        """Refuse rows above the leaf level.

        Parameters
        ----------
        dict_node : dict
            The inner node.
        tuple_path : tuple of str
            The labels leading to it.

        Raises
        ------
        ValueError
            If it has rows.
        """
        if dict_node.get("values"):
            raise ValueError(
                f"{self.str_source_key}: {tuple_path or 'the root'} has rows above the leaf level"
            )

    def _require_children(
        self, list_children: list[_Table], *, tuple_path: tuple[str, ...]
    ) -> None:
        """Refuse an inner node without children.

        Parameters
        ----------
        list_children : list of dict
            The node's children.
        tuple_path : tuple of str
            The labels leading to it.

        Raises
        ------
        ValueError
            If there is none.
        """
        if not list_children:
            raise ValueError(f"{self.str_source_key}: {tuple_path or 'the root'} has no children")

    def _require_named(self, list_names: list[str]) -> None:
        """Refuse a child without a label.

        Parameters
        ----------
        list_names : list of str
            The labels.

        Raises
        ------
        ValueError
            If one is blank.
        """
        if "" in list_names:
            raise ValueError(f"{self.str_source_key}: a child has no friendlyName")

    def _require_distinct(self, list_names: list[str]) -> None:
        """Refuse two children with the same label.

        Parameters
        ----------
        list_names : list of str
            The labels.

        Raises
        ------
        ValueError
            If one repeats.
        """
        if len(set(list_names)) != len(list_names):
            raise ValueError(f"{self.str_source_key}: two children share the same friendlyName")

    def _frame_from_node(self, dict_table: _Table) -> pd.DataFrame:
        """Name the positional rows of one table object with its own header.

        Field names are stripped, as some arrive padded: a padded name prints as ``PRIC_VAL``
        yet is only reachable as ``"PRIC_VAL "``, and stripping lets a rename map be keyed by the
        real name. Values keep ``object`` dtype: left to infer, pandas widens a column of whole
        numbers
        and nulls to ``float64`` (96 becomes 96.0), which :func:`apply_dtypes` refuses as lossy.

        Parameters
        ----------
        dict_table : _Table
            The root ``table`` object, or a leaf of its ``children``.

        Returns
        -------
        pd.DataFrame
            The rows under ``UPPER_SNAKE_CASE`` column names, or an empty frame.

        Raises
        ------
        ValueError
            When a single-page table comes back full, or a row holds an unnamed value.
        """
        list_values: list[object] = dict_table.get("values") or []
        if not list_values:
            return pd.DataFrame()
        self._require_room(len(list_values))

        dict_renames = self.dict_field_renames or {}
        list_fields: list[str] = [
            str(dict_col["name"]).strip()
            for dict_col in dict_table.get("columns", [])
            if isinstance(dict_col, dict)
        ]
        list_cols: list[str] = [
            pascal_to_upper_snake(dict_renames.get(str_field, str_field))
            for str_field in list_fields
        ]
        return pd.DataFrame(
            _trim_unnamed_tail(list_values, int_cols=len(list_cols)),
            columns=list_cols,
            dtype=object,
        )

    def _require_room(self, int_rows: int) -> None:
        """Refuse a full single page, as the table may go on.

        The page size applies to each table of the payload, so each leaf is checked on its own.

        Parameters
        ----------
        int_rows : int
            Rows in one table.

        Raises
        ------
        ValueError
            If the only page asked for is full.
        """
        if self.int_max_pages == 1 and int_rows >= self.int_page_size:
            raise ValueError(
                f"{self.str_source_key}: the single page is full ({int_rows} rows); "
                "the table may have more pages and the data would be cut off"
            )
