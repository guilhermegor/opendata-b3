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
"""

from __future__ import annotations

import base64
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import re

import pandas as pd

from opendata_b3._internal.config.contracts.market_files.debentures_characteristics import (
    DEBENTURES_CHARACTERISTICS,
)
from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import ContractError, find_contract_problems
from opendata_b3._internal.utils.text import normalize_text


DEBENTURES_CHARACTERISTICS_URL: str = (
    "https://sistemaswebb3-balcao.b3.com.br/featuresDebenturesProxy/DebenturesCall/GetDownload"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_SOURCE_KEY: str = "debentures_characteristics"
_DECIMAL_COLUMNS: tuple[str, ...] = ("VOLUME_EMISSAO",)
_DATE_COLUMNS: tuple[str, ...] = ("DATA_DE_EMISSAO", "DATA_DE_VENCIMENTO")
# pt-BR number: dot thousands, comma decimals.
_RE_NUMBER: re.Pattern[str] = re.compile(r"\d{1,3}(?:\.\d{3})*(?:,\d+)?")
_RE_NOT_NAME: re.Pattern[str] = re.compile(r"[^a-z0-9]+")
_HEADER_AND_ONE_ROW: int = 2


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
        list_problems = find_contract_problems(df_raw, cls_contract=DEBENTURES_CHARACTERISTICS)
        if list_problems:
            raise ContractError(list_problems)
        for str_col in _DECIMAL_COLUMNS:
            df_raw[str_col] = df_raw[str_col].map(
                DebenturesCharacteristicsReader._parse_number, na_action="ignore"
            )
        for str_col in _DATE_COLUMNS:
            df_raw[str_col] = df_raw[str_col].map(
                DebenturesCharacteristicsReader._to_iso_date, na_action="ignore"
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
        try:
            str_csv = base64.b64decode(bytes_body, validate=True).decode("cp1252")
        except ValueError as err:
            raise ContractError([f"body is not base64 of cp1252 text: {err}"]) from err
        # A body cut short can still be valid base64: the closing blank line shows it is whole.
        if not str_csv.endswith("\r\n\r\n"):
            raise ContractError(["the export does not end in a blank line: truncated download?"])
        list_lines = str_csv.rstrip("\r\n").splitlines()
        if len(list_lines) < _HEADER_AND_ONE_ROW:
            raise ContractError(["the export has no data row"])
        list_names = [
            _RE_NOT_NAME.sub("_", normalize_text(str_label)).strip("_").upper()
            for str_label in list_lines[0].removesuffix(";").split(";")
        ]
        if "" in list_names or len(set(list_names)) != len(list_names):
            raise ContractError([f"empty or repeated column name: {list_names}"])
        list_rows = [str_line.split(";") for str_line in list_lines[1:]]
        # Rows may also close with ";", as the header does: all of them or none, so that one
        # stray separator is never mistaken for it.
        if all(len(row) == len(list_names) + 1 and not row[-1] for row in list_rows):
            list_rows = [row[:-1] for row in list_rows]
        list_records: list[list[str | None]] = []
        for int_line, list_fields in enumerate(list_rows, start=2):
            if len(list_fields) != len(list_names):
                raise ContractError(
                    [f"line {int_line} has {len(list_fields)} fields, not {len(list_names)}"]
                )
            # B3 quotes nothing today; if it starts to, the quotes must not end up in a value.
            if any(str_field.startswith('"') for str_field in list_fields):
                raise ContractError([f"line {int_line} has a quoted field"])
            list_records.append([str_field or None for str_field in list_fields])
        return list_names, list_records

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
