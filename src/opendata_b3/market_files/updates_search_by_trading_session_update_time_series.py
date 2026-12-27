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
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.html_table import parse_html_tables
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter
from opendata_b3._internal.utils.tabular_reader import ContractError, find_contract_problems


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


class UpdatesSearchByTradingSessionUpdateTimeSeriesReader(IngestionReader):
    """Reader for the refresh timestamps of B3's *Pesquisa por pregão* files.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded page (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    """

    def __init__(
        self, path_raw: Path | None = None, *, cls_logger: LogEmitter | None = None
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        path_raw : pathlib.Path, optional
            Directory in which to keep the downloaded page (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()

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
        from opendata_b3._internal.utils.http_downloader import download_file

        with raw_workspace(self.path_raw) as path_dir:
            path_page = download_file(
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
        list_records: list[list[str]] = []
        int_tables = 0
        for table in parse_html_tables(str_html):
            if not table.list_rows:
                continue
            list_header = [c.str_text for c in table.list_rows[0]]
            # rows are padded to the widest one: a wider row leaves blanks after the header
            while list_header and not list_header[-1]:
                list_header.pop()
            if len(list_header) != _ROW_WIDTH or tuple(list_header[2:]) != _HEADER_TAIL:
                continue
            int_tables += 1
            int_before = len(list_records)
            for int_row, row in enumerate(table.list_rows[1:], start=1):
                list_cells = [cell.str_text for cell in row]
                if any(list_cells[_ROW_WIDTH:]):
                    raise ContractError(
                        [f"row {int_row} of {list_header[0]!r} is wider than the header"]
                    )
                if not list_cells[1] or not list_cells[3]:
                    raise ContractError(
                        [f"row {int_row} of {list_header[0]!r} has a blank file name or stamp"]
                    )
                list_records.append([list_header[0], list_cells[1], list_cells[3]])
            if len(list_records) == int_before:
                cls_logger.log_message(
                    f"{_SOURCE_KEY}: table {list_header[0]!r} lists no file rows",
                    str_level="warning",
                )
        if int_tables != _N_TABLES:
            raise ContractError(
                [
                    f"expected {_N_TABLES} tables with the header tail {list(_HEADER_TAIL)}, "
                    f"found {int_tables}"
                ]
            )
        if not list_records:
            raise ContractError(["both tables are present but list no file rows"])
        df_raw = pd.DataFrame(list_records, columns=list(_COLUMNS), dtype=object)
        ser_ts = pd.to_datetime(df_raw["ATUALIZACAO"], format="%d/%m/%y %H:%M", errors="coerce")
        if ser_ts.isna().any():
            str_bad = df_raw["ATUALIZACAO"][ser_ts.isna()].iloc[0]
            raise ContractError([f"ATUALIZACAO is not dd/mm/yy HH:MM: {str_bad!r}"])
        df_raw["ATUALIZACAO"] = ser_ts.dt.strftime("%Y-%m-%d %H:%M:%S")
        list_problems = find_contract_problems(
            df_raw, cls_contract=UPDATES_SEARCH_BY_TRADING_SESSION_UPDATE_TIME_SERIES
        )
        if list_problems:
            raise ContractError(list_problems)
        return apply_dtypes(
            df_raw,
            dict_dtypes={"INFERIDO_GRUPO": "str", "ARQUIVOS_CLEARING_B3": "str"},
            list_datetime_cols=["ATUALIZACAO"],
        )
