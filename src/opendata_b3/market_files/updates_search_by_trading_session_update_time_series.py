"""Update time series — when each file of *Pesquisa por pregão* was last refreshed.

Reads B3's page *Pesquisa por pregão* (Boletins diários)::

    www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/
    boletins-diarios/pesquisa-por-pregao/pesquisa-por-pregao/

The page lists every downloadable file in two tables (``Arquivos - Clearing B3`` and ``Cenários de
risco``) with the columns ``Data`` (a date picker, no value) and ``Atualização`` (when B3 last
refreshed the file, ``dd/mm/yy HH:MM``). One row is returned per file. The old stpstone reader
walked fixed XPaths up to 99 rows per table; here the tables are parsed whole, and the reader
fails with :class:`ContractError` when the header changes or
the page no longer has exactly two such tables. ``ATUALIZACAO`` is naive B3 local time
(America/Sao_Paulo).

Columns: ``INFERIDO_GRUPO`` (header of the table the file sits in; inferred),
``ARQUIVOS_CLEARING_B3`` (the file's name as published, Portuguese and English joined by a space,
text) and ``ATUALIZACAO`` (``datetime``). Some rows carry B3's own discontinuation notice
inside the name; it is kept verbatim. The page has no reference date; the provenance
``updated_at`` is when it was fetched.

Usage::

    from opendata_b3.market_files import UpdatesSearchByTradingSessionUpdateTimeSeriesReader

    df = UpdatesSearchByTradingSessionUpdateTimeSeriesReader().read()
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from opendata_b3._internal.config.contracts.market_files.updates_search_by_trading_session_update_time_series import (  # noqa: E501
    UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES,
)
from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.html_table import HtmlTable, parse_html_tables
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    require_contract,
)
from opendata_b3._internal.utils.typing import type_checker


SEARCH_BY_TRADING_SESSION_URL: str = (
    "https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/"
    "boletins-diarios/pesquisa-por-pregao/pesquisa-por-pregao/"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_SOURCE_KEY: str = "updates_search_by_trading_session_update_time_series"
_HEADER_TAIL: tuple[str, ...] = ("Data", "Atualização")
_N_TABLES: int = 2
_COLUMNS: tuple[str, ...] = UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES.tuple_required
_ROW_WIDTH: int = 4


@type_checker
def _padded_header(table: HtmlTable) -> list[str]:
    """Return the first row's texts without the blanks a wider row pads it with.

    Parameters
    ----------
    table : HtmlTable
        A table with at least one row.

    Returns
    -------
    list of str
        The header.
    """
    list_header = [c.str_text for c in table.list_rows[0]]
    while list_header and not list_header[-1]:
        list_header.pop()
    return list_header


@type_checker
def _data_header(table: HtmlTable) -> list[str] | None:
    """Return the header of a file table, or ``None`` for any other table.

    Parameters
    ----------
    table : HtmlTable
        A table of the page.

    Returns
    -------
    list of str or None
        The header.
    """
    list_header = _padded_header(table) if table.list_rows else []
    bool_data = len(list_header) == _ROW_WIDTH and tuple(list_header[2:]) == _HEADER_TAIL
    return list_header if bool_data else None


@type_checker
def _file_records(table: HtmlTable, *, str_title: str) -> list[list[str]]:
    """Return one record per file row of a table.

    Parameters
    ----------
    table : HtmlTable
        A file table.
    str_title : str
        Its group title.

    Returns
    -------
    list of list of str
        Group, file name and update stamp.
    """
    return [
        _file_record([cell.str_text for cell in row], int_row=int_row, str_title=str_title)
        for int_row, row in enumerate(table.list_rows[1:], start=1)
    ]


@type_checker
def _file_record(list_cells: list[str], *, int_row: int, str_title: str) -> list[str]:
    """Check one file row.

    Parameters
    ----------
    list_cells : list of str
        Its cells.
    int_row : int
        Its position.
    str_title : str
        The group.

    Returns
    -------
    list of str
        Group, file name and update stamp.
    """
    _require_within_header(list_cells, int_row=int_row, str_title=str_title)
    _require_name_and_stamp(list_cells, int_row=int_row, str_title=str_title)
    return [str_title, list_cells[1], list_cells[3]]


@type_checker
def _require_within_header(list_cells: list[str], *, int_row: int, str_title: str) -> None:
    """Refuse a row with text beyond the header.

    Parameters
    ----------
    list_cells : list of str
        Its cells.
    int_row : int
        Its position.
    str_title : str
        The group.

    Raises
    ------
    ContractError
        If it is wider.
    """
    if any(list_cells[_ROW_WIDTH:]):
        raise ContractError([f"row {int_row} of {str_title!r} is wider than the header"])


@type_checker
def _require_name_and_stamp(list_cells: list[str], *, int_row: int, str_title: str) -> None:
    """Refuse a row without a file name or a stamp.

    Parameters
    ----------
    list_cells : list of str
        Its cells.
    int_row : int
        Its position.
    str_title : str
        The group.

    Raises
    ------
    ContractError
        If either is blank.
    """
    if not list_cells[1] or not list_cells[3]:
        raise ContractError([f"row {int_row} of {str_title!r} has a blank file name or stamp"])


@type_checker
def _warn_if_empty(list_rows: list[list[str]], *, str_title: str, cls_logger: LogEmitter) -> None:
    """Warn about a file table without rows.

    Parameters
    ----------
    list_rows : list of list of str
        The table's records.
    str_title : str
        The group.
    cls_logger : LogEmitter
        Where to warn.
    """
    if not list_rows:
        cls_logger.log_message(
            f"{_SOURCE_KEY}: table {str_title!r} lists no file rows", str_level="warning"
        )


@type_checker
def _require_tables(int_tables: int) -> None:
    """Refuse a page without the expected file tables.

    Parameters
    ----------
    int_tables : int
        File tables found.

    Raises
    ------
    ContractError
        If the number differs.
    """
    if int_tables != _N_TABLES:
        raise ContractError(
            [
                f"expected {_N_TABLES} tables with the header tail {list(_HEADER_TAIL)}, "
                f"found {int_tables}"
            ]
        )


@type_checker
def _require_file_rows(list_records: list[list[str]]) -> None:
    """Refuse tables that list no file at all.

    Parameters
    ----------
    list_records : list of list of str
        The records.

    Raises
    ------
    ContractError
        If there is none.
    """
    if not list_records:
        raise ContractError(["both tables are present but list no file rows"])


@type_checker
def _iso_stamps(series_stamps: pd.Series) -> pd.Series:
    """Rewrite ``dd/mm/yy HH:MM`` stamps as ISO.

    Parameters
    ----------
    series_stamps : pandas.Series
        The stamp column.

    Returns
    -------
    pandas.Series
        ISO text.

    Raises
    ------
    ContractError
        If a value has another shape.
    """
    series_ts = pd.to_datetime(series_stamps, format="%d/%m/%y %H:%M", errors="coerce")
    if series_ts.isna().any():
        str_bad = series_stamps[series_ts.isna()].iloc[0]
        raise ContractError([f"ATUALIZACAO is not dd/mm/yy HH:MM: {str_bad!r}"])
    return series_ts.dt.strftime("%Y-%m-%d %H:%M:%S")


class UpdatesSearchByTradingSessionUpdateTimeSeriesReader(IngestionReader):
    """Reader for the refresh timestamps of B3's *Pesquisa por pregão* files.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded page (bronze layer).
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
            Directory in which to keep the downloaded page (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule for the download; ``None`` uses the seam's default.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def read(self) -> pd.DataFrame:
        """Download the page and return one row per listed file.

        Returns
        -------
        pd.DataFrame
            ``INFERIDO_GRUPO``, ``ARQUIVOS_CLEARING_B3`` and ``ATUALIZACAO``, provenance
            appended.

        Raises
        ------
        ContractError
            If the page does not have exactly two tables ending in ``Data / Atualização``, no
            file row is listed, an ``Atualização`` is not ``dd/mm/yy HH:MM``, or the
            frame violates the contract.
        """
        with raw_workspace(self.path_raw) as path_dir:
            path_page = http_downloader.downloader_for(self._cls_retry_policy)(
                SEARCH_BY_TRADING_SESSION_URL, path_dest=path_dir / "page.html"
            )
            df_typed = self._to_frame(
                path_page.read_text(encoding="utf-8"), cls_logger=self._cls_logger
            )
            self._cls_logger.log_message(
                f"{_SOURCE_KEY}: {len(df_typed)} rows read", str_level="info"
            )
            return stamp_provenance(
                df_typed,
                str_url=SEARCH_BY_TRADING_SESSION_URL,
                cls_contract=UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES,
                str_content_hash=hash_artifact(path_page),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    @staticmethod
    def _to_frame(str_html: str, *, cls_logger: LogEmitter | None = None) -> pd.DataFrame:
        """Build the contract-validated, typed frame from the page source.

        Parameters
        ----------
        str_html : str
            The page source.
        cls_logger : LogEmitter, optional
            Sink for the warning about a table without file rows; defaults to a stdlib-backed
            :class:`LogEmitter`.

        Returns
        -------
        pd.DataFrame
            The typed frame, before provenance.

        Raises
        ------
        ContractError
            If the page does not have exactly two tables ending in ``Data / Atualização``, a
            row is wider than the header or has a blank file name or stamp, an
            ``Atualização`` is not ``dd/mm/yy HH:MM``, or the frame violates the contract.
        """
        cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        list_tables = [
            (list_header, table)
            for table in parse_html_tables(str_html)
            if (list_header := _data_header(table)) is not None
        ]
        list_records: list[list[str]] = []
        for list_header, table in list_tables:
            list_rows = _file_records(table, str_title=list_header[0])
            _warn_if_empty(list_rows, str_title=list_header[0], cls_logger=cls_logger)
            list_records.extend(list_rows)
        _require_tables(len(list_tables))
        _require_file_rows(list_records)
        df_raw = pd.DataFrame(list_records, columns=list(_COLUMNS), dtype=object)
        df_raw["ATUALIZACAO"] = _iso_stamps(df_raw["ATUALIZACAO"])
        require_contract(df_raw, cls_contract=UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES)
        return apply_dtypes(
            df_raw,
            dict_dtypes={"INFERIDO_GRUPO": "str", "ARQUIVOS_CLEARING_B3": "str"},
            list_datetime_cols=["ATUALIZACAO"],
        )
