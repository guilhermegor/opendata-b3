"""What the collateral readers share: the download behind a page link, and the sheet cleaning.

B3's *Garantias* pages are static HTML linking a ZIP of hand-maintained ``.xlsx`` workbooks. A
link is picked by its **text**, never by position, and a missing or ambiguous one fails the read.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
import re
from urllib.parse import unquote, urljoin

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import convert_columns
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3._internal.utils.text import normalize_text
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import extract_all


DISTRIBUTION_NAME: str = "opendata-b3"
_DAY_FIRST = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
_ANCHOR = re.compile(r'<a\b[^>]*?\bhref="([^"]*)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")


@type_checker
def find_zip_url(str_html: str, *, str_page_url: str, str_link_text: str) -> str:
    """Return the absolute URL of the ``.zip`` link whose text holds ``str_link_text``.

    Parameters
    ----------
    str_html : str
        The page source.
    str_page_url : str
        The URL the page was fetched from, which the relative ``href`` is resolved against.
    str_link_text : str
        Text the link must contain, whitespace collapsed and markup removed.

    Returns
    -------
    str
        The absolute ZIP URL.

    Raises
    ------
    ContractError
        If the page has no such link, or has more than one with different targets.
    """
    set_urls = {
        urljoin(str_page_url, str_href)
        for str_href, str_inner in _ANCHOR.findall(str_html)
        if str_link_text in " ".join(_TAG.sub(" ", str_inner).split())
        and unquote(str_href).lower().endswith(".zip")
    }
    if len(set_urls) != 1:
        raise ContractError(
            [f"expected one '{str_link_text}' .zip link on the page, found {sorted(set_urls)}"]
        )
    return next(iter(set_urls))


@type_checker
def _iso_from_text(str_clean: str) -> str:
    """Write a ``dd/mm/yyyy`` or ISO date as ISO.

    Parameters
    ----------
    str_clean : str
        The stripped text.

    Returns
    -------
    str
        The ISO date.

    Raises
    ------
    ValueError
        If it is not a real date in either shape.
    """
    cls_match = _DAY_FIRST.fullmatch(str_clean)
    if cls_match is not None:
        int_day, int_month, int_year = map(int, cls_match.groups())
        return date(int_year, int_month, int_day).isoformat()
    return datetime.fromisoformat(str_clean).date().isoformat()


@type_checker
def parse_date(str_value: str, *, str_label: str) -> str:
    """Return a date cell as ISO ``YYYY-MM-DD``, dropping any time of day.

    A sheet holds real Excel dates (read as ``2027-01-01 00:00:00``) and ``dd/mm/yyyy`` text side
    by side, so each cell is parsed by its own shape rather than by a column-wide format.

    Parameters
    ----------
    str_value : str
        The cell text.
    str_label : str
        The column's name in the source, for the error message.

    Returns
    -------
    str
        The date, ISO formatted.

    Raises
    ------
    ContractError
        If the cell is neither shape.
    """
    try:
        return _iso_from_text(str_value.strip())
    except ValueError as err:
        raise ContractError([f"{str_label} is neither dd/mm/yyyy nor ISO: {str_value!r}"]) from err


@type_checker
def _require_distinct_names(list_names: list[str]) -> None:
    """Refuse two columns that end up with the same name.

    Parameters
    ----------
    list_names : list of str
        Every final column name.

    Raises
    ------
    ContractError
        If one repeats.
    """
    list_clash = sorted({name for name in list_names if list_names.count(name) > 1})
    if list_clash:
        raise ContractError([f"two columns become the same name: {list_clash}"])


@type_checker
def _require_rows(df_sheet: pd.DataFrame) -> None:
    """Refuse a sheet with a header and no row.

    Parameters
    ----------
    df_sheet : pandas.DataFrame
        The sheet.

    Raises
    ------
    ContractError
        If it is empty.
    """
    if df_sheet.empty:
        raise ContractError(["the sheet has a header and no row"])


@type_checker
def clean_sheet(
    df_raw: pd.DataFrame,
    *,
    tuple_source: tuple[str, ...],
    tuple_columns: tuple[str, ...],
    tuple_reserved: tuple[str, ...] = (),
) -> pd.DataFrame:
    """Rename a sheet's columns and strip its cells, keeping any column B3 added.

    A column B3 adds flows through as text, per the contracts convention.

    Parameters
    ----------
    df_raw : pd.DataFrame
        The sheet as read, all text, with B3's own header labels.
    tuple_source : tuple of str
        The header labels the contract requires.
    tuple_columns : tuple of str
        Their names in the returned frame, in the same order.
    tuple_reserved : tuple of str, optional
        Names the reader adds afterwards, which no sheet column may take.

    Returns
    -------
    pd.DataFrame
        The renamed, stripped text frame. An added column keeps its label in ``UPPER_SNAKE``.

    Raises
    ------
    ContractError
        If the sheet has a header and no row, or an added header becomes a name already taken.
    """
    list_unnamed = [
        col
        for col in df_raw.columns
        if str(col).startswith("Unnamed:") and df_raw[col].isna().all()
    ]
    df_sheet = df_raw.drop(columns=list_unnamed)
    dict_extra = {
        col: normalize_text(str(col)).upper().replace(" ", "_")
        for col in df_sheet.columns
        if col not in tuple_source
    }
    _require_distinct_names([*tuple_columns, *tuple_reserved, *dict_extra.values()])
    df_sheet = df_sheet[[*tuple_source, *dict_extra]].rename(
        columns={**dict(zip(tuple_source, tuple_columns, strict=True)), **dict_extra}
    )
    convert_columns(
        df_sheet, list_cols=list(df_sheet.columns), fn_convert=lambda series: series.str.strip()
    )
    _require_rows(df_sheet)
    return df_sheet


@type_checker
def require_filled(df_sheet: pd.DataFrame, *, tuple_columns: tuple[str, ...]) -> None:
    """Refuse a sheet with a blank cell in an identifier column.

    Parameters
    ----------
    df_sheet : pd.DataFrame
        The cleaned sheet.
    tuple_columns : tuple of str
        Columns that must be filled on every row.

    Raises
    ------
    ContractError
        If a cell is missing or empty.
    """
    list_blank = [col for col in tuple_columns if df_sheet[col].fillna("").eq("").any()]
    if list_blank:
        raise ContractError([f"{list_blank[0]} is blank on at least one row"])


class BaseWarrantiesReader(IngestionReader):
    """Shared construction and download of the collateral readers.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded page and ZIP (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the downloads.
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
            Directory in which to keep the downloaded page and ZIP (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule for the downloads.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def _download_workbooks(
        self,
        str_page_url: str,
        *,
        fn_find: Callable[[str], str],
        path_dir: Path,
        str_source_key: str,
    ) -> tuple[str, Path, list[Path]]:
        """Fetch the page, follow its ZIP link and extract the workbooks.

        Parameters
        ----------
        str_page_url : str
            The page holding the link.
        fn_find : callable
            Returns the ZIP URL from the page source.
        path_dir : pathlib.Path
            Workspace directory.
        str_source_key : str
            Prefix of every file name: two readers download a ZIP of the same name.

        Returns
        -------
        tuple of (str, pathlib.Path, list of pathlib.Path)
            The ZIP URL, the downloaded ZIP and its ``.xlsx`` members, sorted.
        """
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        path_page = fn_download(str_page_url, path_dest=path_dir / f"{str_source_key}_page.html")
        str_zip_url = fn_find(path_page.read_text(encoding="utf-8"))
        path_zip = fn_download(
            str_zip_url,
            path_dest=path_dir
            / f"{str_source_key}_{http_downloader.url_filename(unquote(str_zip_url))}",
        )
        list_xlsx = sorted(
            path
            for path in extract_all(
                path_zip, path_dest_dir=path_dir / f"{str_source_key}_workbook"
            )
            if path.suffix.lower() == ".xlsx"
        )
        return str_zip_url, path_zip, list_xlsx
