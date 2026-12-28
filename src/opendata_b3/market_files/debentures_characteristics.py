"""Debenture register — B3's *Características de Debêntures* CSV export.

The ``Exportar CSV`` button of the debentures page (*Histórico de negócios, segmento balcão*)
calls a plain ``GET`` with no parameters, which returns the whole register::

    sistemaswebb3-balcao.b3.com.br/featuresDebenturesProxy/DebenturesCall/GetDownload

B3 publishes no layout document: the layout is **inferred from the live payload** (2026-12-26).
The response body is the CSV encoded in base64; the CSV is cp1252, ``;``-separated and CRLF. Its
header line ends in ``;``, the data rows do not, and one blank line closes the file. This is the
register (one row per debenture), not the session's trades of
:mod:`opendata_b3.daily_bulletin.debentures_business`.

Columns are the header labels in UPPER_SNAKE, accents stripped. ``VOLUME_EMISSAO`` is
:class:`~decimal.Decimal`, ``DATA_DE_EMISSAO`` and ``DATA_DE_VENCIMENTO`` are ``date``
(``01/01/9999`` is kept as B3 sends it), everything else is text as served, including the leading
space of values such as ``" 100% DI +6,50%"``. An empty field is missing. A column B3 adds is
kept as text. The file has no reference date; the provenance ``updated_at`` is when it was
fetched.

``N° da Emissão`` and ``N° da série`` are served with the degree sign (U+00B0) and become
``N_DA_EMISSAO`` and ``N_DA_SERIE``; the sample in issue #387 spells them with the ordinal
(U+00BA).

Usage::

    from opendata_b3.market_files import DebenturesCharacteristicsReader

    df = DebenturesCharacteristicsReader().read()

``_RE_NUMBER``: pt-BR number: dot thousands, comma decimals.
"""

from __future__ import annotations

import base64
from datetime import datetime
from decimal import Decimal
from operator import methodcaller
from pathlib import Path
import re

import pandas as pd

from opendata_b3._internal.config.contracts.market_files.debentures_characteristics import (
    DEBENTURES_CHARACTERISTICS,
)
from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes, convert_columns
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
from opendata_b3._internal.utils.text import normalize_text
from opendata_b3._internal.utils.typing import type_checker


DEBENTURES_CHARACTERISTICS_URL: str = (
    "https://sistemaswebb3-balcao.b3.com.br/featuresDebenturesProxy/DebenturesCall/GetDownload"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_SOURCE_KEY: str = "debentures_characteristics"
_DECIMAL_COLUMNS: tuple[str, ...] = ("VOLUME_EMISSAO",)
_DATE_COLUMNS: tuple[str, ...] = ("DATA_DE_EMISSAO", "DATA_DE_VENCIMENTO")
_RE_NUMBER: re.Pattern[str] = re.compile(r"\d{1,3}(?:\.\d{3})*(?:,\d+)?")
_RE_NOT_NAME: re.Pattern[str] = re.compile(r"[^a-z0-9]+")
_HEADER_AND_ONE_ROW: int = 2


@type_checker
def _decode_export(bytes_body: bytes) -> str:
    """Decode the base64 body into the export's text.

    Parameters
    ----------
    bytes_body : bytes
        The downloaded body.

    Returns
    -------
    str
        The CSV text.

    Raises
    ------
    ContractError
        If it is not base64 of cp1252 text.
    """
    try:
        return base64.b64decode(bytes_body, validate=True).decode("cp1252")
    except ValueError as err:
        raise ContractError([f"body is not base64 of cp1252 text: {err}"]) from err


@type_checker
def _require_whole(str_csv: str) -> None:
    """Refuse a cut export: a body cut short can still be valid base64.

    The closing blank line shows it is whole.

    Parameters
    ----------
    str_csv : str
        The CSV text.

    Raises
    ------
    ContractError
        If it does not end in a blank line.
    """
    if not str_csv.endswith("\r\n\r\n"):
        raise ContractError(["the export does not end in a blank line: truncated download?"])


@type_checker
def _require_data_row(list_lines: list[str]) -> None:
    """Refuse an export without a data row.

    Parameters
    ----------
    list_lines : list of str
        Header and rows.

    Raises
    ------
    ContractError
        If there is no row.
    """
    if len(list_lines) < _HEADER_AND_ONE_ROW:
        raise ContractError(["the export has no data row"])


@type_checker
def _column_names(str_header: str) -> list[str]:
    """Turn the header line into column names.

    Parameters
    ----------
    str_header : str
        The first line.

    Returns
    -------
    list of str
        Upper-case names.

    Raises
    ------
    ContractError
        If a name is empty or repeats.
    """
    list_names = [
        _RE_NOT_NAME.sub("_", normalize_text(str_label)).strip("_").upper()
        for str_label in str_header.removesuffix(";").split(";")
    ]
    if "" in list_names or len(set(list_names)) != len(list_names):
        raise ContractError([f"empty or repeated column name: {list_names}"])
    return list_names


@type_checker
def _drop_closing_separators(list_rows: list[list[str]], *, int_width: int) -> list[list[str]]:
    """Drop the empty field rows carry when they close with ``;``, as the header does.

    Only when all of them or none do, so that one stray separator is never mistaken for it.

    Parameters
    ----------
    list_rows : list of list of str
        The split rows.
    int_width : int
        Number of columns.

    Returns
    -------
    list of list of str
        The rows.
    """
    bool_closed = all(len(row) == int_width + 1 and not row[-1] for row in list_rows)
    return [row[:-1] for row in list_rows] if bool_closed else list_rows


@type_checker
def _require_field_count(list_fields: list[str], *, int_line: int, int_width: int) -> None:
    """Refuse a row of another width.

    Parameters
    ----------
    list_fields : list of str
        The row.
    int_line : int
        Its line number.
    int_width : int
        Number of columns.

    Raises
    ------
    ContractError
        If the width differs.
    """
    if len(list_fields) != int_width:
        raise ContractError([f"line {int_line} has {len(list_fields)} fields, not {int_width}"])


@type_checker
def _record(list_fields: list[str], *, int_line: int, int_width: int) -> list[str | None]:
    """Check one row and write its empty fields as ``None``.

    B3 quotes nothing today; if it starts to, the quotes must not end up in a value.

    Parameters
    ----------
    list_fields : list of str
        The row.
    int_line : int
        Its line number.
    int_width : int
        Number of columns.

    Returns
    -------
    list of str or None
        The values.

    Raises
    ------
    ContractError
        If a field is quoted.
    """
    _require_field_count(list_fields, int_line=int_line, int_width=int_width)
    if any(str_field.startswith('"') for str_field in list_fields):
        raise ContractError([f"line {int_line} has a quoted field"])
    return [str_field or None for str_field in list_fields]


class DebenturesCharacteristicsReader(IngestionReader):
    """Reader for B3's debenture register.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded body, still base64 (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Retry schedule of the download; ``None`` keeps the downloader's default.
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
            Directory in which to keep the downloaded body (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Retry schedule of the download.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def read(self) -> pd.DataFrame:
        """Download the whole register and return it as one typed frame.

        Returns
        -------
        pd.DataFrame
            One row per debenture, the contract's columns, provenance appended.

        Raises
        ------
        ContractError
            If the body is not base64 of a cp1252 CSV, has no data row, a row's width differs
            from the header's, a value does not parse or a contract column is missing.
        """
        with raw_workspace(self.path_raw) as path_dir:
            path_body = http_downloader.downloader_for(self._cls_retry_policy)(
                DEBENTURES_CHARACTERISTICS_URL, path_dest=path_dir / "Debentures.b64"
            )
            df_typed = self._to_frame(path_body.read_bytes())
            self._cls_logger.log_message(
                f"{_SOURCE_KEY}: {len(df_typed)} rows read", str_level="info"
            )
            return stamp_provenance(
                df_typed,
                str_url=DEBENTURES_CHARACTERISTICS_URL,
                cls_contract=DEBENTURES_CHARACTERISTICS,
                str_content_hash=hash_artifact(path_body),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    @staticmethod
    def _to_frame(bytes_body: bytes) -> pd.DataFrame:
        """Build the contract-validated, typed frame from the response body.

        Parameters
        ----------
        bytes_body : bytes
            The body as served: the CSV in base64.

        Returns
        -------
        pd.DataFrame
            The typed frame, before provenance.

        Raises
        ------
        ContractError
            See :meth:`read`.
        """
        list_names, list_records = DebenturesCharacteristicsReader._split_csv(bytes_body)
        df_raw = pd.DataFrame(list_records, columns=list_names, dtype=object)
        require_contract(df_raw, cls_contract=DEBENTURES_CHARACTERISTICS)
        convert_columns(
            df_raw,
            list_cols=list(_DECIMAL_COLUMNS),
            fn_convert=methodcaller(
                "map", DebenturesCharacteristicsReader._parse_number, na_action="ignore"
            ),
        )
        convert_columns(
            df_raw,
            list_cols=list(_DATE_COLUMNS),
            fn_convert=methodcaller(
                "map", DebenturesCharacteristicsReader._to_iso_date, na_action="ignore"
            ),
        )
        set_typed = {*_DECIMAL_COLUMNS, *_DATE_COLUMNS}
        return apply_dtypes(
            df_raw,
            dict_dtypes={str_col: "str" for str_col in list_names if str_col not in set_typed},
            list_date_cols=_DATE_COLUMNS,
            list_decimal_cols=_DECIMAL_COLUMNS,
        )

    @staticmethod
    def _split_csv(bytes_body: bytes) -> tuple[list[str], list[list[str | None]]]:
        """Decode the body and split it into column names and equally wide rows.

        Parameters
        ----------
        bytes_body : bytes
            The body as served.

        Returns
        -------
        tuple of (list of str, list of list)
            Column names and data rows, an empty field as ``None``.

        Raises
        ------
        ContractError
            If the body is not base64 of cp1252 text, does not end in a blank line, has no data
            row, a column name is empty or repeated, a row's width differs from the header's, or
            a field is quoted.
        """
        str_csv = _decode_export(bytes_body)
        _require_whole(str_csv)
        list_lines = str_csv.rstrip("\r\n").splitlines()
        _require_data_row(list_lines)
        list_names = _column_names(list_lines[0])
        list_rows = _drop_closing_separators(
            [str_line.split(";") for str_line in list_lines[1:]], int_width=len(list_names)
        )
        return list_names, [
            _record(list_fields, int_line=int_line, int_width=len(list_names))
            for int_line, list_fields in enumerate(list_rows, start=2)
        ]

    @staticmethod
    def _parse_number(str_value: str) -> Decimal:
        """Parse a pt-BR number exactly.

        Parameters
        ----------
        str_value : str
            E.g. ``255.000.000,00``.

        Returns
        -------
        decimal.Decimal
            The value, at the source's own scale.

        Raises
        ------
        ContractError
            If the text is not a pt-BR number.
        """
        if not _RE_NUMBER.fullmatch(str_value):
            raise ContractError([f"not a pt-BR number: {str_value!r}"])
        return Decimal(str_value.replace(".", "").replace(",", "."))

    @staticmethod
    def _to_iso_date(str_value: str) -> str:
        """Turn ``dd/mm/yyyy`` into ISO, so the date parser never reads it month-first.

        Parameters
        ----------
        str_value : str
            The date as served.

        Returns
        -------
        str
            ``yyyy-mm-dd``.

        Raises
        ------
        ContractError
            If the text is not a ``dd/mm/yyyy`` date.
        """
        try:
            return datetime.strptime(str_value, "%d/%m/%Y").date().isoformat()
        except ValueError as err:
            raise ContractError([f"date is not dd/mm/yyyy: {str_value!r}"]) from err
