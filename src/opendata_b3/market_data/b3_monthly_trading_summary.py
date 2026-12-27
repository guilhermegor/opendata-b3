"""B3 monthly trading summary (*Resumo Mensal de Negociação*) by company and market.

Reads the static page ``bvmf.bmfbovespa.com.br/sig/FormConsultaNegociacoes.asp``, which holds two
tables for one company code and one closed month: the company's trades and volume per market
(*Resumo de Negociações*) and the same for the whole exchange (*Totais por Mercado*). Both come
back in one frame, ``INFERIDO_TABELA`` telling them apart. Total rows stay as published, so
filter before summing. The company table's two percentage rows are left out. A market name B3
leaves blank stays missing. Counts are ``Int64`` and volumes exact ``Decimal``.

The page's download (``FormConsultaResumosExcel.asp``) is an Excel frameset whose sheet repeats
these two tables, so the page is read.

Usage::

    from datetime import date

    from opendata_b3.market_data import B3MonthlyTradingSummaryReader

    df = B3MonthlyTradingSummaryReader("PETR", reference_month=date(2026, 11, 1)).read()
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import re
from urllib import error
from urllib.parse import parse_qs, urlencode, urlsplit

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_monthly_trading_summary import (
    B3_MONTHLY_TRADING_SUMMARY,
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
from opendata_b3.market_data._base_theoretical_portfolio_reader import _br_decimal_text


MONTHLY_TRADING_SUMMARY_URL: str = "https://bvmf.bmfbovespa.com.br/sig/FormConsultaNegociacoes.asp"
_DISTRIBUTION_NAME: str = "opendata-b3"
_SOURCE_KEY: str = "b3_monthly_trading_summary"
_COMPANY_TITLE: str = "Resumo de Negociações"
_EXCHANGE_TITLE: str = "Totais por Mercado"
_NO_TRADE: str = "Este papel não teve negociação no período selecionado"
_PERCENT_ROWS: tuple[str, ...] = ("Participação Empresa/Setor", "Participação Setor/BOVESPA")
_TOTAL_ROW: str = "Total Geral"
_MONTHS: tuple[str, ...] = (
    "Jan",
    "Fev",
    "Mar",
    "Abr",
    "Mai",
    "Jun",
    "Jul",
    "Ago",
    "Set",
    "Out",
    "Nov",
    "Dez",
)
_COUNT_COLS: tuple[str, ...] = ("NEGOCIACOES", "NEGOCIACOES_12M")
_VOLUME_COLS: tuple[str, ...] = ("VOLUME_R", "VOLUME_R_12M")
_VALUE_COLS: tuple[str, ...] = ("NEGOCIACOES", "VOLUME_R", "NEGOCIACOES_12M", "VOLUME_R_12M")
_COUNT_TEXT = re.compile(r"\d{1,3}(\.\d{3})*")
_VOLUME_TEXT = re.compile(r"\d{1,3}(\.\d{3})*(,\d+)?")


@type_checker
def _refusal_message(cls_cause: BaseException | None) -> str | None:
    """Return the message of B3's refusal redirect, if that is what the download failed on.

    Parameters
    ----------
    cls_cause : BaseException or None
        What the download error was raised from.

    Returns
    -------
    str or None
        The message, or ``None`` for any other failure.
    """
    if not isinstance(cls_cause, error.HTTPError):
        return None
    str_location = cls_cause.headers.get("location", "")
    dict_query = parse_qs(urlsplit(str_location).query, encoding="latin-1")
    return dict_query.get("strMensagemErro", [None])[0]


@type_checker
def _find_table(str_html: str, *, str_title: str) -> list[list[str]]:
    """Return the rows under the one table row titled ``str_title``.

    Parameters
    ----------
    str_html : str
        The page.
    str_title : str
        The section title.

    Returns
    -------
    list of list of str
        The rows after the title.

    Raises
    ------
    ContractError
        If the title does not appear exactly once.
    """
    list_tables = [
        [[cell.str_text for cell in row] for row in table.list_rows]
        for table in parse_html_tables(str_html)
    ]
    list_found = [
        list_rows[int_idx + 1 :]
        for list_rows in list_tables
        for int_idx, row in enumerate(list_rows)
        if row and row[0] == str_title
    ]
    if len(list_found) != 1:
        raise ContractError([f"expected one table titled {str_title!r}, found {len(list_found)}"])
    return list_found[0]


@type_checker
def _cut_at_exchange(list_rows: list[list[str]]) -> list[list[str]]:
    """End the company section where the exchange one starts, in the same outer table.

    Parameters
    ----------
    list_rows : list of list of str
        The rows.

    Returns
    -------
    list of list of str
        The rows before the exchange title.
    """
    int_end = next(
        (int_idx for int_idx, row in enumerate(list_rows) if row[0] == _EXCHANGE_TITLE),
        len(list_rows),
    )
    return list_rows[:int_end]


@type_checker
def _data_rows(list_rows: list[list[str]], *, str_title: str) -> list[list[str]]:
    """Return the data rows of a section, without its header and percentage rows.

    Parameters
    ----------
    list_rows : list of list of str
        The section.
    str_title : str
        Its title.

    Returns
    -------
    list of list of str
        The data rows.

    Raises
    ------
    ContractError
        If there are none.
    """
    list_data = [row for row in list_rows[2:] if row[0] not in _PERCENT_ROWS]
    if not list_data:
        raise ContractError([f"no rows under {str_title!r}"])
    return list_data


@type_checker
def _parse_values(df_raw: pd.DataFrame, *, str_col: str) -> None:
    """Check one value column's spelling and convert it in place.

    Parameters
    ----------
    df_raw : pandas.DataFrame
        The frame.
    str_col : str
        The column.

    Raises
    ------
    ContractError
        If a value is not a number.
    """
    re_text = _COUNT_TEXT if str_col in _COUNT_COLS else _VOLUME_TEXT
    list_bad = [text for text in df_raw[str_col] if not re_text.fullmatch(text)]
    if list_bad:
        raise ContractError([f"{str_col} is not a number: {list_bad[0]!r}"])
    df_raw[str_col] = df_raw[str_col].map(_br_decimal_text)


@type_checker
def _check_total_rows(df_company: pd.DataFrame) -> None:
    """Refuse a company table whose rows do not add up to its total row.

    Parameters
    ----------
    df_company : pandas.DataFrame
        The company section, not empty.
    """
    series_is_total = df_company["MERCADO"] == _TOTAL_ROW
    _require_one_total(int(series_is_total.sum()))
    for str_col in _VALUE_COLS:
        _check_column_total(df_company[str_col], series_is_total=series_is_total, str_col=str_col)


@type_checker
def _require_one_total(int_totals: int) -> None:
    """Refuse a company table without exactly one total row.

    Parameters
    ----------
    int_totals : int
        Number of total rows.

    Raises
    ------
    ContractError
        If it is not one.
    """
    if int_totals != 1:
        raise ContractError([f"company table has no single {_TOTAL_ROW!r} row"])


@type_checker
def _check_column_total(
    series_column: pd.Series, *, series_is_total: pd.Series, str_col: str
) -> None:
    """Refuse a column whose rows do not add up to the total.

    Parameters
    ----------
    series_column : pandas.Series
        The column.
    series_is_total : pandas.Series
        Marks the total row.
    str_col : str
        The column's name.

    Raises
    ------
    ContractError
        If the sum differs.
    """
    series_values = series_column.map(Decimal)
    decimal_sum = sum(series_values[~series_is_total], Decimal(0))
    if decimal_sum != series_values[series_is_total].iloc[0]:
        raise ContractError([f"company rows do not add up to {_TOTAL_ROW} in {str_col}"])


class B3MonthlyTradingSummaryReader(IngestionReader):
    """Reader for one company's monthly trading summary and the exchange totals of that month.

    Parameters
    ----------
    company_code : str
        B3 company code, e.g. ``"PETR"``.
    reference_month : datetime.date
        The month to read; only its year and month are used.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded page (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink.
    cls_retry_policy : RetryPolicy, optional
        Injected retry schedule.

    Raises
    ------
    ValueError
        If ``company_code`` is not letters and digits only.
    """

    def __init__(
        self,
        company_code: str,
        *,
        reference_month: date,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        company_code : str
            B3 company code, e.g. ``"PETR"``.
        reference_month : datetime.date
            The month to read; only its year and month are used.
        path_raw : pathlib.Path, optional
            Directory in which to keep the downloaded page (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink.
        cls_retry_policy : RetryPolicy, optional
            Injected retry schedule.

        Raises
        ------
        ValueError
            If ``company_code`` is not letters and digits only.
        """
        if not re.fullmatch(r"[A-Za-z0-9]+", company_code):
            raise ValueError(f"company_code must be letters and digits, got {company_code!r}")
        self.company_code = company_code.upper()
        self.reference_month = date(reference_month.year, reference_month.month, 1)
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def read(self) -> pd.DataFrame:
        """Download the page and return both tables as one typed, stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per table and market, provenance appended. A company without trades in the
            month has only the exchange rows.

        Raises
        ------
        ValueError
            If B3 refuses the company or month (the current month included).
        ContractError
            If the page is not the expected summary, a cell is not a number or the company rows
            do not add up to B3's ``Total Geral``.
        OSError
            If the download fails.
        """
        str_url = MONTHLY_TRADING_SUMMARY_URL + "?" + self._query()
        str_version = resolve_package_version(_DISTRIBUTION_NAME)
        with raw_workspace(self.path_raw) as path_dir:
            path_page = path_dir / (
                f"{_SOURCE_KEY}_{self.company_code}_{self.reference_month:%Y%m}.html"
            )
            try:
                http_downloader.downloader_for(self._cls_retry_policy)(
                    str_url,
                    path_dest=path_page,
                    str_user_agent=http_downloader._USER_AGENT,
                )
            except OSError as cls_err:
                self._raise_refusal(cls_err)
                raise
            df_typed = self._to_frame(path_page.read_text(encoding="latin-1"))
            self._cls_logger.log_message(
                f"{_SOURCE_KEY}: {len(df_typed)} rows read", str_level="info"
            )
            return stamp_provenance(
                df_typed,
                str_url=str_url,
                cls_contract=B3_MONTHLY_TRADING_SUMMARY,
                str_content_hash=hash_artifact(path_page),
                str_package_version=str_version,
            )

    def _query(self) -> str:
        """Build the page's query string.

        Returns
        -------
        str
            The encoded parameters for this company and month.
        """
        return urlencode(
            {
                "strTipoResumo": "RES_NEGOCIACOES",
                "strSocEmissora": self.company_code,
                "strDtReferencia": f"{self.reference_month:%m/%Y}",
                "strIdioma": "P",
                "intCodNivel": 1,
                "intCodCtrl": 100,
            },
            safe="/",
        )

    def _raise_refusal(self, cls_err: OSError) -> None:
        """Raise B3's own message when the failure is a redirect to its error page.

        Parameters
        ----------
        cls_err : OSError
            The download failure.

        Raises
        ------
        ValueError
            If the source redirected with a ``strMensagemErro``.
        """
        str_message = _refusal_message(cls_err.__cause__)
        if str_message is not None:
            raise ValueError(
                f"B3 refused {self.company_code} {self.reference_month:%m/%Y}: {str_message}"
            ) from cls_err

    def _to_frame(self, str_html: str) -> pd.DataFrame:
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
            If a title or header is not the expected one, a cell is not a number, the company
            rows do not add up to ``Total Geral`` or the frame violates the contract.
        """
        list_company = self._read_section(
            str_html, str_title=_COMPANY_TITLE, str_label="Mercado de Ações"
        )
        list_exchange = self._read_section(
            str_html, str_title=_EXCHANGE_TITLE, str_label="Mercado"
        )
        list_records = [
            [str_title, self.company_code, self.reference_month.isoformat(), *row]
            for str_title, list_rows in (
                (_COMPANY_TITLE, list_company),
                (_EXCHANGE_TITLE, list_exchange),
            )
            for row in list_rows
        ]
        df_raw = pd.DataFrame(
            list_records, columns=list(B3_MONTHLY_TRADING_SUMMARY.tuple_required), dtype=object
        )
        df_raw["MERCADO"] = df_raw["MERCADO"].replace("", None)
        for str_col in _VALUE_COLS:
            _parse_values(df_raw, str_col=str_col)
        self._check_total(df_raw[df_raw["INFERIDO_TABELA"] == _COMPANY_TITLE])
        require_contract(df_raw, cls_contract=B3_MONTHLY_TRADING_SUMMARY)
        return apply_dtypes(
            df_raw,
            dict_dtypes={
                "INFERIDO_TABELA": "str",
                "INFERIDO_CODIGO_DA_EMPRESA": "str",
                "MERCADO": "str",
                **{str_col: "Int64" for str_col in _COUNT_COLS},
            },
            list_date_cols=["INFERIDO_MES_DE_REFERENCIA"],
            list_decimal_cols=_VOLUME_COLS,
        )

    def _read_section(self, str_html: str, *, str_title: str, str_label: str) -> list[list[str]]:
        """Return the data rows under one table title, after checking its two header rows.

        Parameters
        ----------
        str_html : str
            The page source.
        str_title : str
            The title row that opens the section.
        str_label : str
            The header of the section's first column.

        Returns
        -------
        list of list of str
            Five cells per row, percentage rows left out; empty only when B3 says the company
            had no trades.

        Raises
        ------
        ContractError
            If the title is missing or repeated, a header differs (another month included) or
            there is no data row.
        """
        list_rows = _cut_at_exchange(_find_table(str_html, str_title=str_title))
        if str_title == _COMPANY_TITLE and list_rows and list_rows[0][0] == _NO_TRADE:
            return []
        self._require_header(list_rows, str_title=str_title, str_label=str_label)
        return _data_rows(list_rows, str_title=str_title)

    def _require_header(
        self, list_rows: list[list[str]], *, str_title: str, str_label: str
    ) -> None:
        """Refuse a section whose two header rows are not the expected ones.

        Parameters
        ----------
        list_rows : list of list of str
            The section.
        str_title : str
            Its title.
        str_label : str
            Label of the first column.

        Raises
        ------
        ContractError
            If the header differs.
        """
        int_first = self.reference_month.year * 12 + self.reference_month.month - 12
        str_month = self._month_label(int_first + 11)
        str_window = f"{self._month_label(int_first)} - {str_month}"
        list_header = [
            ["", *[f"Totais dos pregões Ref: {str_month}"] * 2]
            + [f"Totais dos pregões Ref: {str_window}"] * 2,
            [str_label, *["Negociações", "Volume (R$)"] * 2],
        ]
        if list_rows[:2] != list_header:
            raise ContractError([f"{str_title!r} header is {list_rows[:2]}, not {list_header}"])

    @staticmethod
    def _month_label(int_months: int) -> str:
        """Format a month count (``year * 12 + month - 1``) as the page does, ``Nov/2026``.

        Parameters
        ----------
        int_months : int
            Months since year zero.

        Returns
        -------
        str
            The page's month label.
        """
        int_year, int_month = divmod(int_months, 12)
        return f"{_MONTHS[int_month]}/{int_year}"

    @staticmethod
    def _check_total(df_company: pd.DataFrame) -> None:
        """Check the company rows add up to the ``Total Geral`` row B3 publishes.

        Parameters
        ----------
        df_company : pd.DataFrame
            The company rows, numbers as plain decimal text.

        Raises
        ------
        ContractError
            If a company table has rows and no single total, or a column does not add up.
        """
        if df_company.empty:
            return
        _check_total_rows(df_company)
