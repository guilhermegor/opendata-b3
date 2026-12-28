"""Shared lifecycle for B3's theoretical-portfolio datasets (``indexProxy/indexCall``).

One JSON endpoint serves every index's portfolio of the day::

    sistemaswebb3-listados.b3.com.br/indexProxy/indexCall/GetPortfolioDay/<base64(JSON)>

where the JSON is ``{"language", "pageNumber", "pageSize", "index", "segment"}``. The response is
``{"page": {pageNumber, pageSize, totalRecords, totalPages}, "header": {...}, "results": [...]}``.

Pagination is driven by the **declared total**, never by a fixed page. The stpstone seed asked for
``pageNumber=1, pageSize=120`` and stopped, which silently lost 28 of the 148 ``IBRA`` assets
(21.224% of the index weight). :meth:`_BaseTheoreticalPortfolioReader.read` instead pages until
``page.totalPages`` is reached and raises when the assembled row count differs from
``page.totalRecords``, so a short or echoed page can never pass as a complete portfolio.

The endpoint only serves the current day's portfolio; it has no date parameter, so the readers
take no ``date_ref`` — the portfolio's own date is the ``DATE`` column (``header.date``).

Numbers arrive as pt-BR text (``"0,567"``, ``"478.975.645"``). Weights and the reductor become
exact :class:`decimal.Decimal` (never a binary float); counted quantities become ``Int64``.

``_ROW_FIELDS``: Fields a ``results`` row is known to carry (live, 2026-12-08); any other field
is drift.

``_ROW_COLUMNS``: API row field -> published column, the key in UPPER_SNAKE.
"""

from __future__ import annotations

import base64
from datetime import datetime
from functools import partial
import itertools
import json
from operator import methodcaller
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes, convert_columns
from opendata_b3._internal.utils.provenance import (
    hash_artifacts,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import (
    FileContract,
    require_contract,
)
from opendata_b3._internal.utils.typing import type_checker


PORTFOLIO_URL_BASE: str = (
    "https://sistemaswebb3-listados.b3.com.br/indexProxy/indexCall/GetPortfolioDay"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_PAGE_SIZE: int = 120
_ROW_FIELDS: frozenset[str] = frozenset(
    {"segment", "cod", "asset", "type", "part", "partAcum", "theoricalQty"}
)
_ROW_COLUMNS: dict[str, str] = {
    "cod": "COD",
    "asset": "ASSET",
    "type": "TYPE",
    "part": "PART",
    "partAcum": "PART_ACUM",
    "theoricalQty": "THEORICAL_QTY",
    "segment": "SEGMENT",
}
_DTYPES: dict[str, str] = {
    "INFERIDO_INDICE": "str",
    "COD": "str",
    "ASSET": "str",
    "TYPE": "str",
    "SEGMENT": "str",
    "THEORICAL_QTY": "Int64",
    "HEADER_THEORICAL_QTY": "Int64",
}
_DECIMAL_COLS: tuple[str, ...] = ("PART", "PART_ACUM", "REDUCTOR")
_REQUIRED_ATTRS: tuple[str, ...] = ("str_source_key", "str_index_code", "cls_contract")


@type_checker
def _br_decimal_text(value: object) -> str | None:
    """Turn a pt-BR number (``"13.912.462,33861700"``) into a plain decimal string.

    Parameters
    ----------
    value : object
        The source cell: pt-BR text, or ``None``.

    Returns
    -------
    str or None
        ``"13912462.33861700"`` (the source's own scale kept), or ``None`` for a missing value.
    """
    if value is None:
        return None
    return str(value).strip().replace(".", "").replace(",", ".")


@type_checker
def _br_integer(value: object) -> int | None:
    """Turn a thousands-separated count (``"478.975.645"``) into an ``int``.

    Parameters
    ----------
    value : object
        The source cell: dot-grouped digits, or ``None``.

    Returns
    -------
    int or None
        The count, or ``None`` for a missing value.
    """
    text = _br_decimal_text(value)
    return None if text is None else int(text)


class _PageBlock(TypedDict):
    """The ``page`` block of one answer."""

    totalPages: int
    totalRecords: int


class _Payload(TypedDict):
    """The parts of one answer this reader uses."""

    header: dict[str, object]
    page: _PageBlock
    results: list[dict[str, object]]


class _BaseTheoreticalPortfolioReader(IngestionReader):
    """Template base for one index's theoretical portfolio.

    Subclasses set :attr:`str_source_key`, :attr:`str_index_code` and :attr:`cls_contract`.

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
    str_index_code : str
        B3's index code sent as ``index`` (``IBOV``, ``IBRA``, ``IBXL``).
    cls_contract : FileContract
        The contract the assembled frame must satisfy.
    """

    str_source_key: str
    str_index_code: str
    cls_contract: FileContract

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail loudly at class creation when a required attribute is missing.

        Parameters
        ----------
        **kwargs : object
            Forwarded to :meth:`object.__init_subclass__`.

        Raises
        ------
        NotImplementedError
            If the subclass does not set every attribute in ``_REQUIRED_ATTRS``.
        """
        super().__init_subclass__(**kwargs)
        list_missing = [name for name in _REQUIRED_ATTRS if not hasattr(cls, name)]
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
            Directory in which to keep downloaded files; ``None`` uses a temporary workspace.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Retry schedule for transient download failures.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def build_url(self, int_page: int) -> str:
        """Return the endpoint URL for one page of this index's portfolio.

        Parameters
        ----------
        int_page : int
            The 1-indexed page to request.

        Returns
        -------
        str
            The URL, with the request JSON base64-encoded into the path.
        """
        str_json = json.dumps(
            {
                "language": "pt-br",
                "pageNumber": int_page,
                "pageSize": _PAGE_SIZE,
                "index": self.str_index_code,
                "segment": "1",
            },
            separators=(",", ":"),
        )
        return f"{PORTFOLIO_URL_BASE}/{base64.b64encode(str_json.encode()).decode()}"

    def read(self) -> pd.DataFrame:
        """Fetch every page of the portfolio and return one typed, stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per asset, provenance columns appended.

        Raises
        ------
        ValueError
            If the pages do not add up to the declared ``totalRecords``, a page is empty before
            ``totalPages`` is reached, or a row carries a field the contract does not know.
        ContractError
            If the assembled frame violates :attr:`cls_contract`.
        """
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        with raw_workspace(self.path_raw) as path_dir:
            list_rows, list_pages, dict_header = self._read_all_pages(
                fn_download, path_dir=path_dir
            )
            df_typed = self._to_frame(
                cast("list[dict[str, object]]", list_rows),
                dict_header=cast("dict[str, object]", dict_header),
            )
            return stamp_provenance(
                df_typed,
                str_url=self.build_url(1),
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifacts(list_pages),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    def _read_all_pages(
        self, fn_download: http_downloader.DownloadFn, *, path_dir: Path
    ) -> tuple[list[object], list[Path], object]:
        """Download every page the first one declares and check the total.

        Parameters
        ----------
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where pages are written.

        Returns
        -------
        tuple
            Rows, page files and the header block.
        """
        list_pages: list[Path] = []
        list_rows: list[object] = []
        fn_fetch = partial(
            self._fetch_page, fn_download=fn_download, path_dir=path_dir, list_pages=list_pages
        )
        dict_first = cast("_Payload", fn_fetch(1))
        dict_header = dict_first["header"]
        int_total_pages = int(dict_first["page"]["totalPages"])
        int_total_records = int(dict_first["page"]["totalRecords"])
        iter_payloads = itertools.chain([dict_first], map(fn_fetch, range(2, int_total_pages + 1)))
        for int_page, dict_payload in enumerate(iter_payloads, start=1):
            list_page_rows = cast("_Payload", dict_payload)["results"]
            self._require_page_rows(
                list_page_rows, int_page=int_page, int_total_pages=int_total_pages
            )
            list_rows.extend(list_page_rows)
            self._cls_logger.log_message(
                f"{self.str_source_key}: page {int_page}/{int_total_pages} fetched "
                f"({len(list_page_rows)} rows)",
                str_level="info",
            )
        self._require_total(len(list_rows), int_total_records=int_total_records)
        return list_rows, list_pages, dict_header

    def _fetch_page(
        self,
        int_page: int,
        *,
        fn_download: http_downloader.DownloadFn,
        path_dir: Path,
        list_pages: list[Path],
    ) -> object:
        """Download and parse one page.

        Parameters
        ----------
        int_page : int
            The page number.
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where the page is written.
        list_pages : list of pathlib.Path
            Collects the written file.

        Returns
        -------
        object
            The parsed payload.
        """
        path_page = fn_download(
            self.build_url(int_page),
            path_dest=path_dir / f"{self.str_source_key}_page_{int_page:04d}.json",
        )
        list_pages.append(path_page)
        return json.loads(path_page.read_text(encoding="utf-8"))

    def _require_page_rows(
        self, list_rows: object, *, int_page: int, int_total_pages: int
    ) -> None:
        """Refuse an empty page.

        Parameters
        ----------
        list_rows : object
            The page's rows.
        int_page : int
            Its number.
        int_total_pages : int
            Declared pages.

        Raises
        ------
        ValueError
            If it has no rows.
        """
        if not list_rows:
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

    def _to_frame(
        self, list_rows: list[dict[str, object]], *, dict_header: dict[str, object]
    ) -> pd.DataFrame:
        """Build the contract-validated, typed frame from the raw rows and header.

        ``TYPE`` arrives padded to a fixed width (``"ON      NM"``), so its spaces are collapsed.

        Parameters
        ----------
        list_rows : list of dict
            Every ``results`` row, all pages concatenated.
        dict_header : dict
            The first page's ``header`` (portfolio date and totals).

        Returns
        -------
        pd.DataFrame
            The typed frame, before provenance.

        Raises
        ------
        ValueError
            If a row carries a field outside the known set.
        ContractError
            If the frame violates :attr:`cls_contract`.
        """
        for dict_row in list_rows:
            self._require_known_fields(dict_row)
        str_date = datetime.strptime(str(dict_header["date"]), "%d/%m/%y").date().isoformat()
        df_raw = pd.DataFrame(
            {
                "DATE": str_date,
                "INFERIDO_INDICE": self.str_index_code,
                **{
                    col: [dict_row.get(field) for dict_row in list_rows]
                    for field, col in _ROW_COLUMNS.items()
                },
                "HEADER_THEORICAL_QTY": _br_integer(dict_header["theoricalQty"]),
                "REDUCTOR": _br_decimal_text(dict_header["reductor"]),
            },
            dtype=object,
        )
        convert_columns(
            df_raw,
            list_cols=["PART", "PART_ACUM"],
            fn_convert=methodcaller("map", _br_decimal_text),
        )
        df_raw["THEORICAL_QTY"] = df_raw["THEORICAL_QTY"].map(_br_integer)
        df_raw["TYPE"] = df_raw["TYPE"].map(lambda txt: " ".join(txt.split()) if txt else txt)
        require_contract(df_raw, cls_contract=self.cls_contract)
        return apply_dtypes(
            df_raw,
            dict_dtypes=_DTYPES,
            list_date_cols=["DATE"],
            list_decimal_cols=_DECIMAL_COLS,
        )

    def _require_known_fields(self, dict_row: object) -> None:
        """Refuse a row with an undeclared field.

        Parameters
        ----------
        dict_row : object
            One row.

        Raises
        ------
        ValueError
            If it has one.
        """
        set_unknown = set(cast("dict[str, object]", dict_row)) - _ROW_FIELDS
        if set_unknown:
            raise ValueError(f"{self.str_source_key}: unknown row field(s) {sorted(set_unknown)}")
