"""Options settlement calendar — expiry dates of options on stocks and indices.

Reads B3's static page *Calendário de vencimentos de opções sobre ações e índices*::

    www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/
    calendario-de-negociacao/vencimentos/calendario-de-vencimentos-de-opcoes-sobre-acoes-e-indices/

The page holds one accordion tab per calendar year (2026 and 2027 on 2026-12-08), each a table
with the header ``Mês`` / ``Dia`` / ``Detalhe`` and one row per expiry. ``Detalhe`` names the
underlying: ``Vencimento de opções sobre ações``, ``... sobre Ibovespa`` or ``... sobre Índice
Brasil-50``. B3 publishes no layout document, so the page's header is the contract and the reader
fails with :class:`ContractError` when it changes. The page carries the full date, so no year or
date is derived (the old stpstone reader rebuilt it from positions).

Columns are the header labels in UPPER_SNAKE: ``MES`` (month name, text), ``DIA`` (``date``,
published as ``dd/mm/yyyy``) and ``DETALHE`` (text). The page has no reference date; the
provenance ``updated_at`` is when it was fetched.

Usage::

    from opendata_b3.market_files import OptionsSettlementCalendarReader

    df = OptionsSettlementCalendarReader().read()
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from opendata_b3._internal.config.contracts.market_files.options_settlement_calendar import (
    OPTIONS_SETTLEMENT_CALENDAR,
)
from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.html_table import parse_html_tables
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


SETTLEMENT_CALENDAR_URL: str = (
    "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
    "para-participantes-e-traders/calendario-de-negociacao/vencimentos/"
    "calendario-de-vencimentos-de-opcoes-sobre-acoes-e-indices/"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_SOURCE_KEY: str = "options_settlement_calendar"
_HEADER: tuple[str, ...] = ("Mês", "Dia", "Detalhe")
_COLUMNS: tuple[str, ...] = ("MES", "DIA", "DETALHE")


@type_checker
def _calendar_records(str_html: str) -> list[list[str]]:
    """Return the body rows of every table with the calendar header.

    Parameters
    ----------
    str_html : str
        The page.

    Returns
    -------
    list of list of str
        Cell texts.
    """
    return [
        [cell.str_text for cell in row]
        for table in parse_html_tables(str_html)
        if table.list_rows and tuple(c.str_text for c in table.list_rows[0]) == _HEADER
        for row in table.list_rows[1:]
    ]


@type_checker
def _require_records(list_records: list[list[str]]) -> None:
    """Refuse a page without the calendar.

    Parameters
    ----------
    list_records : list of list of str
        The rows.

    Raises
    ------
    ContractError
        If there is none.
    """
    if not list_records:
        raise ContractError([f"no table with the header {list(_HEADER)} on the page"])


@type_checker
def _require_cells(list_records: list[list[str]]) -> None:
    """Refuse a row of another width.

    Parameters
    ----------
    list_records : list of list of str
        The rows.

    Raises
    ------
    ContractError
        Showing the first such row.
    """
    list_bad = [rec for rec in list_records if len(rec) != len(_COLUMNS)]
    if list_bad:
        raise ContractError([f"row is not {len(_COLUMNS)} cells wide: {list_bad[0]}"])


@type_checker
def _iso_days(series_days: pd.Series) -> pd.Series:
    """Rewrite ``dd/mm/yyyy`` as ISO so the date parser never reads it month-first.

    Parameters
    ----------
    series_days : pandas.Series
        The day column.

    Returns
    -------
    pandas.Series
        ISO text.

    Raises
    ------
    ContractError
        If a value has another shape.
    """
    series_iso = pd.to_datetime(series_days, format="%d/%m/%Y", errors="coerce")
    if series_iso.isna().any():
        str_bad = series_days[series_iso.isna()].iloc[0]
        raise ContractError([f"DIA is not dd/mm/yyyy: {str_bad!r}"])
    return series_iso.dt.strftime("%Y-%m-%d")


class OptionsSettlementCalendarReader(IngestionReader):
    """Reader for B3's options settlement (expiry) calendar.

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
        """Download the page and return every year's expiries as one typed frame.

        Returns
        -------
        pd.DataFrame
            One row per expiry, ``MES``, ``DIA`` and ``DETALHE``, provenance appended.

        Raises
        ------
        ContractError
            If the page has no calendar table, or a table's header differs from the contract.
        """
        with raw_workspace(self.path_raw) as path_dir:
            path_page = http_downloader.downloader_for(self._cls_retry_policy)(
                SETTLEMENT_CALENDAR_URL, path_dest=path_dir / f"{_SOURCE_KEY}_page.html"
            )
            df_typed = self._to_frame(path_page.read_text(encoding="utf-8"))
            self._cls_logger.log_message(
                f"{_SOURCE_KEY}: {len(df_typed)} rows read", str_level="info"
            )
            return stamp_provenance(
                df_typed,
                str_url=SETTLEMENT_CALENDAR_URL,
                cls_contract=OPTIONS_SETTLEMENT_CALENDAR,
                str_content_hash=hash_artifact(path_page),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    @staticmethod
    def _to_frame(str_html: str) -> pd.DataFrame:
        """Build the contract-validated, typed frame from the page source.

        Parameters
        ----------
        str_html : str
            The page source.

        Returns
        -------
        pd.DataFrame
            The typed frame, before provenance.

        Raises
        ------
        ContractError
            If no table has the ``Mês / Dia / Detalhe`` header, a row is not three cells wide or
            a ``Dia`` is not ``dd/mm/yyyy``, or the frame violates the contract.
        """
        list_records = _calendar_records(str_html)
        _require_records(list_records)
        _require_cells(list_records)
        df_raw = pd.DataFrame(list_records, columns=list(_COLUMNS), dtype=object)
        df_raw["DIA"] = _iso_days(df_raw["DIA"])
        require_contract(df_raw, cls_contract=OPTIONS_SETTLEMENT_CALENDAR)
        return apply_dtypes(
            df_raw, dict_dtypes={"MES": "str", "DETALHE": "str"}, list_date_cols=["DIA"]
        )
