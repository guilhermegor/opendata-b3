"""Historical sigma — historical volatility of the Ibovespa and of listed securities.

Reads B3's ``securitiesVolatilityProxy/SecuritiesVolatilityCall/GetListVolatilities`` (the page
"Volatilidades dos ativos > Desvio-Padrão"), a JSON endpoint behind::

    sistemaswebb3-listados.b3.com.br/securitiesVolatilityProxy/SecuritiesVolatilityCall/
    GetListVolatilities/<base64(JSON)>

where the JSON is ``{"language", "keyword", "pageNumber", "pageSize"}``. The response is
``{"page": {pageNumber, pageSize, totalRecords, totalPages}, "results": [...]}``. There is no
date parameter: the endpoint serves the current snapshot, so the reader takes no ``date_ref``.

B3 publishes no layout document; the contract is the payload captured on 2026-12-08 (447 rows,
four pages of up to 120) plus the page's own i18n labels: the definition is "volatilidade
calculada através do desvio-padrão histórico dos retornos logarítmicos do ativo no período
considerado", and the trailing number of each key is the window in **months** (1, 3, 6, 12).
The annualisation convention is not stated by B3.

Columns are the JSON keys in upper-snake. Pagination is driven by the declared total, never by a
fixed page: the reader raises when the assembled rows differ from ``page.totalRecords``.

Numbers arrive as pt-BR text (``"0,0174928556845"``, ``"27,77"``) and become exact
:class:`decimal.Decimal` (never a binary float). ``ANNUALIZED_VOLATILITY*`` is in percent units.

Usage::

    from opendata_b3.market_files import HistoricalSigmaReader

    df = HistoricalSigmaReader().read()

``_RE_BR_NUMBER``: pt-BR number: a dot only groups thousands, the comma is the decimal mark.

``_ROW_COLUMNS``: API row key -> published column (the key in upper-snake).
"""

from __future__ import annotations

import base64
from functools import partial
import itertools
import json
from operator import methodcaller
from pathlib import Path
import re
from typing import TypedDict, cast

import pandas as pd

from opendata_b3._internal.config.contracts.market_files.historical_sigma import (
    HISTORICAL_SIGMA,
)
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
    ContractError,
    require_contract,
)
from opendata_b3._internal.utils.text import pascal_to_upper_snake
from opendata_b3._internal.utils.typing import type_checker


SIGMA_URL_BASE: str = (
    "https://sistemaswebb3-listados.b3.com.br/securitiesVolatilityProxy/"
    "SecuritiesVolatilityCall/GetListVolatilities"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_PAGE_SIZE: int = 120
_RE_BR_NUMBER = re.compile(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?")
_SOURCE_KEY: str = "historical_sigma"
_WINDOWS_MONTHS: tuple[int, ...] = (1, 3, 6, 12)
_ROW_COLUMNS: dict[str, str] = {
    "code": "CODE",
    "tradingName": "TRADING_NAME",
    "serie": "SERIE",
    **{f"standardDeviation{m}": f"STANDARD_DEVIATION{m}" for m in _WINDOWS_MONTHS},
    **{f"annualizedVolatility{m}": f"ANNUALIZED_VOLATILITY{m}" for m in _WINDOWS_MONTHS},
}
_DECIMAL_COLS: tuple[str, ...] = tuple(
    col for col in _ROW_COLUMNS.values() if col.startswith(("STANDARD_", "ANNUALIZED_"))
)
_DTYPES: dict[str, str] = {"CODE": "str", "TRADING_NAME": "str", "SERIE": "str"}


class _PageBlock(TypedDict):
    """The ``page`` block of one answer."""

    totalPages: int
    totalRecords: int


class _Payload(TypedDict):
    """The parts of one answer this reader uses."""

    page: _PageBlock
    results: list[dict[str, object]]


@type_checker
def _require_br_number(value: object) -> str:
    """Return the value as text, refusing anything that is not a pt-BR number.

    Parameters
    ----------
    value : object
        The source value.

    Returns
    -------
    str
        The stripped text.

    Raises
    ------
    ContractError
        If it is not pt-BR number text.
    """
    if not isinstance(value, str) or not _RE_BR_NUMBER.fullmatch(value.strip()):
        raise ContractError([f"{_SOURCE_KEY}: expected pt-BR text, got {value!r}"])
    return value.strip()


@type_checker
def _br_decimal_text(value: object) -> str | None:
    """Turn a pt-BR number (``"0,0174928556845"``) into a plain decimal string.

    Parameters
    ----------
    value : object
        The source cell: pt-BR text, or ``None``.

    Returns
    -------
    str or None
        ``"0.0174928556845"`` (the source's own scale kept), or ``None`` for a missing or blank
        value.

    Raises
    ------
    ContractError
        If the cell is not pt-BR text: removing the dot of ``27.77`` would multiply it.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return _require_br_number(value).replace(".", "").replace(",", ".")


@type_checker
def _require_same_total(dict_payload: object, *, int_page: int, int_total_records: int) -> None:
    """Refuse a record total that changes between pages.

    Parameters
    ----------
    dict_payload : object
        The page.
    int_page : int
        Its number.
    int_total_records : int
        The total the first page declared.

    Raises
    ------
    ValueError
        If the total differs.
    """
    if int(cast("_Payload", dict_payload)["page"]["totalRecords"]) != int_total_records:
        raise ValueError(f"{_SOURCE_KEY}: totalRecords changed on page {int_page}")


@type_checker
def _require_page_rows(list_rows: object, *, int_page: int, int_total_pages: int) -> None:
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
        raise ValueError(f"{_SOURCE_KEY}: page {int_page} of {int_total_pages} is empty")


@type_checker
def _require_total(int_rows: int, *, int_total_records: int) -> None:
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
            f"{_SOURCE_KEY}: read {int_rows} rows but the source declares "
            f"totalRecords={int_total_records}"
        )


@type_checker
def _require_row_keys(list_rows: list[dict[str, object]]) -> None:
    """Refuse rows that lack a known key.

    Parameters
    ----------
    list_rows : list of dict
        The rows.

    Raises
    ------
    ContractError
        Listing the missing keys.
    """
    set_missing = {field for row in list_rows for field in _ROW_COLUMNS.keys() - row.keys()}
    if set_missing:
        raise ContractError([f"{_SOURCE_KEY}: missing row key(s) {sorted(set_missing)}"])


class HistoricalSigmaReader(IngestionReader):
    """Reader for B3's historical volatility (sigma) snapshot.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** each downloaded raw JSON page (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download; ``None`` uses the seam's default.
    """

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
            Directory in which to keep each downloaded raw JSON page (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule; ``None`` uses the seam's default.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    @staticmethod
    def build_url(int_page: int) -> str:
        """Return the endpoint URL for one page.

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
            {"language": "pt-br", "keyword": "", "pageNumber": int_page, "pageSize": _PAGE_SIZE},
            separators=(",", ":"),
        )
        return f"{SIGMA_URL_BASE}/{base64.b64encode(str_json.encode()).decode()}"

    def read(self) -> pd.DataFrame:
        """Fetch every page and return one typed, stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per security (plus the Ibovespa), provenance columns appended.

        Raises
        ------
        ValueError
            If the pages do not add up to the declared ``totalRecords``, the declared total changes
            between pages, or a page is empty before ``totalPages`` is reached.
        ContractError
            If a row lacks a contract key, a number is not pt-BR text, or the frame violates the
            contract.
        """
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        with raw_workspace(self.path_raw) as path_dir:
            list_rows, list_pages = self._read_all_pages(fn_download, path_dir=path_dir)
            return stamp_provenance(
                self._to_frame(cast("list[dict[str, object]]", list_rows)),
                str_url=self.build_url(1),
                cls_contract=HISTORICAL_SIGMA,
                str_content_hash=hash_artifacts(list_pages),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    def _read_all_pages(
        self, fn_download: http_downloader.DownloadFn, *, path_dir: Path
    ) -> tuple[list[object], list[Path]]:
        """Download every page the first one declares and check the totals.

        Parameters
        ----------
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where pages are written.

        Returns
        -------
        tuple
            Rows and page files.
        """
        list_pages: list[Path] = []
        list_rows: list[object] = []
        fn_fetch = partial(
            self._fetch_page, fn_download=fn_download, path_dir=path_dir, list_pages=list_pages
        )
        dict_first = cast("_Payload", fn_fetch(1))
        int_total_pages = int(dict_first["page"]["totalPages"])
        int_total_records = int(dict_first["page"]["totalRecords"])
        iter_payloads = itertools.chain([dict_first], map(fn_fetch, range(2, int_total_pages + 1)))
        for int_page, dict_payload in enumerate(iter_payloads, start=1):
            _require_same_total(
                dict_payload, int_page=int_page, int_total_records=int_total_records
            )
            list_page_rows = cast("_Payload", dict_payload)["results"]
            _require_page_rows(list_page_rows, int_page=int_page, int_total_pages=int_total_pages)
            list_rows.extend(list_page_rows)
            self._cls_logger.log_message(
                f"{_SOURCE_KEY}: page {int_page}/{int_total_pages} fetched "
                f"({len(list_page_rows)} rows)",
                str_level="info",
            )
        _require_total(len(list_rows), int_total_records=int_total_records)
        return list_rows, list_pages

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
            path_dest=path_dir / f"{_SOURCE_KEY}_page_{int_page:04d}.json",
        )
        list_pages.append(path_page)
        return json.loads(path_page.read_text(encoding="utf-8"))

    @staticmethod
    def _to_frame(list_rows: list[dict[str, object]]) -> pd.DataFrame:
        """Build the contract-validated, typed frame from the raw rows.

        Keys keep the source's own order. ``SERIE`` arrives padded to a fixed width
        (``"ON      NM"``), so its spaces are collapsed.

        Parameters
        ----------
        list_rows : list of dict
            Every ``results`` row, all pages concatenated.

        Returns
        -------
        pd.DataFrame
            The typed frame, before provenance.

        Raises
        ------
        ContractError
            If a row lacks a contract key, or the frame violates the contract.

        Notes
        -----
        A key B3 adds later flows through as a text column, per the contracts convention.
        """
        _require_row_keys(list_rows)
        dict_extra = {
            field: pascal_to_upper_snake(field)
            for field in dict.fromkeys(key for row in list_rows for key in row)
            if field not in _ROW_COLUMNS
        }
        df_raw = pd.DataFrame(
            {
                col: [dict_row.get(field) for dict_row in list_rows]
                for field, col in {**_ROW_COLUMNS, **dict_extra}.items()
            },
            dtype=object,
        )
        convert_columns(
            df_raw,
            list_cols=list(_DECIMAL_COLS),
            fn_convert=methodcaller("map", _br_decimal_text),
        )
        df_raw["SERIE"] = df_raw["SERIE"].map(lambda txt: " ".join(txt.split()) if txt else txt)
        require_contract(df_raw, cls_contract=HISTORICAL_SIGMA)
        return apply_dtypes(
            df_raw,
            dict_dtypes={**_DTYPES, **dict.fromkeys(dict_extra.values(), "str")},
            list_decimal_cols=_DECIMAL_COLS,
        )
