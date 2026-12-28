"""Shared lifecycle for B3's listed-companies datasets (``listedCompaniesProxy/CompanyCall``).

One GET endpoint per route, the request JSON base64-encoded into the path::

    sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/<route>/<base64(JSON)>

Paged routes answer ``{"page": {totalRecords, totalPages, ...}, "results": [...]}``.
Probed live on 2026-12-08 (see ``docs/backlog/listed-companies-discovery_20261208_183000.md``):

- ``pageNumber=0`` returns page 1 again, so paging starts at 1 and ends at ``totalPages``.
- A ``pageSize`` the server refuses (200 and above) answers HTTP 200 with empty ``results`` and a
  null ``totalRecords``; that is an error here, never "no more data". ``totalRecords == 0`` is the
  legitimate empty answer.
- ``language`` is fixed to ``pt-br``: ``en-us`` flips date and decimal formats.

TLS verification stays on (the downloader's default).
"""

from __future__ import annotations

import base64
from collections.abc import Callable, Set as AbstractSet
from contextlib import AbstractContextManager
from datetime import datetime
from functools import partial
import itertools
import json
from operator import itemgetter
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils.http_downloader import DownloadFn
from opendata_b3._internal.utils.provenance import (
    hash_artifacts,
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


COMPANY_URL_BASE: str = "https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall"
_DISTRIBUTION_NAME: str = "opendata-b3"
_NO_DATE_SENTINEL: str = "31/12/9999"


@type_checker
def br_date_text(value: object) -> str | None:
    """Turn ``dd/mm/aaaa`` into ISO text; the ``31/12/9999`` "no date" sentinel becomes ``None``.

    Parameters
    ----------
    value : object
        The source cell: ``dd/mm/aaaa`` text, or ``None``.

    Returns
    -------
    str or None
        ``aaaa-mm-dd``, or ``None`` for a missing value or the sentinel.
    """
    if value is None or str(value).strip() in {"", _NO_DATE_SENTINEL}:
        return None
    return datetime.strptime(str(value).strip(), "%d/%m/%Y").date().isoformat()


class _PageBlock(TypedDict):
    """The ``page`` block of one answer."""

    totalPages: int
    totalRecords: int | None


class _Payload(TypedDict):
    """The parts of one answer this reader uses."""

    page: _PageBlock
    results: list[dict[str, object]]


class _BaseListedCompaniesReader(IngestionReader):
    """Template base for one ``listedCompaniesProxy`` route.

    Subclasses set the class attributes below and implement :meth:`_to_frame`.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** each downloaded raw JSON page (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download; ``None`` uses the seam's default.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_route : str
        The ``CompanyCall`` route name.
    cls_contract : FileContract
        The contract the assembled frame must satisfy.
    set_fields : frozenset of str
        The JSON keys a ``results`` row is known to carry; any other key is drift.
    int_page_size : int
        ``pageSize`` sent on paged routes.
    """

    str_source_key: str
    str_route: str
    cls_contract: FileContract
    set_fields: frozenset[str] = frozenset()
    int_page_size: int = 100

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
            Directory in which to keep downloaded files; ``None`` uses a temporary workspace.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Retry schedule for transient download failures.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def build_url(self, dict_payload: dict[str, object]) -> str:
        """Return the route URL with ``dict_payload`` base64-encoded into the path.

        Parameters
        ----------
        dict_payload : dict
            The request JSON (``language`` is always ``pt-br``).

        Returns
        -------
        str
            The URL.
        """
        str_json = json.dumps({"language": "pt-br", **dict_payload}, separators=(",", ":"))
        return (
            f"{COMPANY_URL_BASE}/{self.str_route}/{base64.b64encode(str_json.encode()).decode()}"
        )

    def _read_pages(
        self,
        fn_download: DownloadFn,
        *,
        path_dir: Path,
        dict_extra: dict[str, object],
        str_tag: str,
    ) -> tuple[list[dict[str, object]], list[Path], str]:
        """Download every page of one paged query and return its rows.

        Parameters
        ----------
        fn_download : DownloadFn
            The HTTP downloader.
        path_dir : pathlib.Path
            Directory receiving the raw pages.
        dict_extra : dict
            Request fields besides ``language``, ``pageNumber`` and ``pageSize``.
        str_tag : str
            Label for the raw page file names and log lines.

        Returns
        -------
        tuple
            The rows, the raw page paths and the first page's URL.

        Raises
        ------
        ValueError
            If the server refuses the page size, a page is empty before ``totalPages``, or the
            rows do not add up to ``totalRecords``.
        """
        list_rows: list[dict[str, object]] = []
        list_pages: list[Path] = []
        fn_fetch = partial(
            self._fetch_page,
            fn_download=fn_download,
            path_dir=path_dir,
            dict_extra=dict_extra,
            str_tag=str_tag,
            list_pages=list_pages,
        )
        str_first_url, obj_first = fn_fetch(1)
        dict_first = cast("_Payload", obj_first)
        int_total_pages, int_total_records = self._read_totals(dict_first["page"])
        iter_payloads = itertools.chain(
            [dict_first],
            (
                cast("_Payload", fn_fetch(int_next_page)[1])
                for int_next_page in range(2, int_total_pages + 1)
            ),
        )
        for int_page, dict_payload in enumerate(iter_payloads, start=1):
            self._require_page_rows(
                dict_payload,
                int_page=int_page,
                int_total_pages=int_total_pages,
                int_total_records=int_total_records,
            )
            list_rows.extend(dict_payload["results"])
            self._cls_logger.log_message(
                f"{self.str_source_key} {str_tag}: page {int_page}/{int_total_pages} fetched",
                str_level="info",
            )
        self._require_total(len(list_rows), int_total_records=int_total_records)
        return list_rows, list_pages, str_first_url

    def _fetch_page(
        self,
        int_page: int,
        *,
        fn_download: DownloadFn,
        path_dir: Path,
        dict_extra: dict[str, object],
        str_tag: str,
        list_pages: list[Path],
    ) -> tuple[str, object]:
        """Download and parse one page. Pages count from 1: page 0 only echoes page 1.

        Parameters
        ----------
        int_page : int
            The page number.
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where the page is written.
        dict_extra : dict of {str: object}
            Extra query values.
        str_tag : str
            Prefix of the file name.
        list_pages : list of pathlib.Path
            Collects the written file.

        Returns
        -------
        tuple[str, object]
            The URL asked for and the parsed payload.
        """
        str_url = self.build_url(
            {"pageNumber": int_page, "pageSize": self.int_page_size, **dict_extra}
        )
        path_page = fn_download(
            str_url, path_dest=path_dir / f"{str_tag}_page_{int_page:04d}.json"
        )
        list_pages.append(path_page)
        return str_url, json.loads(path_page.read_text(encoding="utf-8"))

    def _read_totals(self, dict_page: object) -> tuple[int, int]:
        """Return the page and record totals the first page declares.

        Parameters
        ----------
        dict_page : object
            The ``page`` block.

        Returns
        -------
        tuple of (int, int)
            Total pages and total records.

        Raises
        ------
        ValueError
            If the source refused the page size.
        """
        dict_block = cast("_PageBlock", dict_page)
        if dict_block["totalRecords"] is None:
            raise ValueError(
                f"{self.str_source_key}: the source refused pageSize="
                f"{self.int_page_size} (empty results, null totalRecords)"
            )
        return int(dict_block["totalPages"]), int(dict_block["totalRecords"])

    def _require_page_rows(
        self,
        dict_payload: object,
        *,
        int_page: int,
        int_total_pages: int,
        int_total_records: int,
    ) -> None:
        """Refuse an empty page of a result that has records.

        Parameters
        ----------
        dict_payload : object
            The page.
        int_page : int
            Its number.
        int_total_pages : int
            Declared pages.
        int_total_records : int
            Declared records.

        Raises
        ------
        ValueError
            If the page has no rows although the source declares some.
        """
        itemgetter("page")(cast("_Payload", dict_payload))
        if int_total_records and not cast("_Payload", dict_payload)["results"]:
            raise ValueError(
                f"{self.str_source_key}: page {int_page} of {int_total_pages} is empty"
            )

    def _require_total(self, int_rows: int, *, int_total_records: int) -> None:
        """Refuse a read that does not add up to the declared total.

        Parameters
        ----------
        int_rows : int
            Rows read.
        int_total_records : int
            Rows the source declares.

        Raises
        ------
        ValueError
            If they differ.
        """
        if int_rows != int_total_records:
            raise ValueError(
                f"{self.str_source_key}: read {int_rows} rows but the source declares "
                f"totalRecords={int_total_records}"
            )

    def _check_fields(self, list_rows: list[dict[str, object]]) -> None:
        """Raise when a row's keys differ from :attr:`set_fields`.

        Parameters
        ----------
        list_rows : list of dict
            The raw rows.

        Raises
        ------
        ValueError
            If a row has an unknown key or lacks a known one.
        """
        for dict_row in list_rows:
            self._check_row_fields(dict_row)

    def _check_row_fields(self, dict_row: object) -> None:
        """Refuse a row that lost a field or gained one.

        Parameters
        ----------
        dict_row : object
            One row.
        """
        self._require_no_missing(self.set_fields - set(cast("dict[str, object]", dict_row)))
        self._require_no_unknown(set(cast("dict[str, object]", dict_row)) - self.set_fields)

    def _require_no_missing(self, set_missing: AbstractSet[str]) -> None:
        """Refuse a vanished field.

        Parameters
        ----------
        set_missing : AbstractSet[str]
            Declared fields the row lacks.

        Raises
        ------
        ValueError
            If there are any.
        """
        if set_missing:
            raise ValueError(
                f"{self.str_source_key}: row field(s) {sorted(set_missing)} disappeared"
            )

    def _require_no_unknown(self, set_unknown: AbstractSet[str]) -> None:
        """Refuse an undeclared field.

        Parameters
        ----------
        set_unknown : AbstractSet[str]
            Fields of the row that are not declared.

        Raises
        ------
        ValueError
            If there are any.
        """
        if set_unknown:
            raise ValueError(f"{self.str_source_key}: unknown row field(s) {sorted(set_unknown)}")

    def _finish(
        self,
        df_raw: pd.DataFrame,
        *,
        str_first_url: str,
        list_pages: list[Path],
        fn_type: Callable[[pd.DataFrame], pd.DataFrame],
    ) -> pd.DataFrame:
        """Validate against the contract, type the frame and stamp provenance.

        Parameters
        ----------
        df_raw : pd.DataFrame
            The text frame.
        str_first_url : str
            URL recorded as provenance.
        list_pages : list of pathlib.Path
            The raw artifacts hashed into the stamp.
        fn_type : Callable
            Applies the reader's dtypes to the validated frame.

        Returns
        -------
        pd.DataFrame
            The typed, stamped frame.

        Raises
        ------
        ContractError
            If the frame violates :attr:`cls_contract`.
        """
        list_problems = find_contract_problems(df_raw, cls_contract=self.cls_contract)
        if list_problems:
            raise ContractError(list_problems)
        return stamp_provenance(
            fn_type(df_raw),
            str_url=str_first_url,
            cls_contract=self.cls_contract,
            str_content_hash=hash_artifacts(list_pages),
            str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
        )

    def _workspace(self) -> AbstractContextManager[Path]:
        """Return the raw-page workspace context manager.

        Returns
        -------
        AbstractContextManager
            Yields the directory for the raw pages.
        """
        return raw_workspace(self.path_raw)
