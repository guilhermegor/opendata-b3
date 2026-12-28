"""Shared lifecycle of the two BDI trade-by-trade files (``drp.b3.com.br``).

The BDI tables ``TickByTickDerivatives`` and ``TickByTickVariableIncome`` answer HTTP 500, so the
trades come from the files B3 publishes per session::

    https://drp.b3.com.br/rapinegocios/tickercsv/<YYYY-MM-DD>?type=<1 or 2>

Each is a ZIP with one ``;``-separated text file, a decimal comma in the price and one line per
trade. A session holds millions of rows (up to 10 million in the files measured), so the file is
streamed in chunks and never held as a list of rows.

The whole member is checked before the first row is returned: a ZIP that does not open or is
damaged, text that is not UTF-8 or holds a NUL byte, a line of another width, a last line without
its line break and a file with no trade all raise :class:`ContractError`.

The file declares no record count, so trades B3 left out of a
well-formed file cannot be detected.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import date
from decimal import Decimal
from functools import partial
import io
from pathlib import Path
import re
from typing import cast
import zipfile
import zlib

import pandas as pd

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
    FileContract,
    iter_csv_chunks,
    require_contract,
)
from opendata_b3._internal.utils.text import pascal_to_upper_snake
from opendata_b3._internal.utils.typing import type_checker


TICK_BY_TICK_DOWNLOAD_BASE: str = "https://drp.b3.com.br/rapinegocios/tickercsv"

_DISTRIBUTION_NAME: str = "opendata-b3"
_ROWS_PER_CHUNK: int = 250_000
_DATE_COLUMNS: tuple[str, ...] = ("DATA_REFERENCIA", "DATA_NEGOCIO")
_PRICE_COLUMN: str = "PRECO_NEGOCIO"
_QUANTITY_COLUMN: str = "QUANTIDADE_NEGOCIADA"
_RE_PRICE: re.Pattern[str] = re.compile(r"-?\d+(?:,\d+)?")


@type_checker
def _check_utf8(bytes_line: bytes, *, int_line: int) -> None:
    """Refuse a line that is not UTF-8.

    Parameters
    ----------
    bytes_line : bytes
        One line of the member.
    int_line : int
        Its 1-based number.

    Raises
    ------
    ContractError
        If the line does not decode.
    """
    try:
        bytes_line.decode("utf-8")
    except UnicodeDecodeError as err:
        raise ContractError([f"line {int_line} is not UTF-8: {err}"]) from err


@type_checker
def _require_single_file(list_names: list[str]) -> str:
    """Return the only file of the ZIP.

    Parameters
    ----------
    list_names : list of str
        Member names.

    Returns
    -------
    str
        The name.

    Raises
    ------
    ContractError
        If there is not exactly one.
    """
    if len(list_names) != 1:
        raise ContractError([f"expected one file in the ZIP, got {list_names}"])
    return list_names[0]


@type_checker
def _require_no_nul(bytes_line: bytes, *, int_line: int) -> None:
    """Refuse a NUL byte: the CSV parser drops what follows it, so a price would be cut.

    Parameters
    ----------
    bytes_line : bytes
        The line.
    int_line : int
        Its number.

    Raises
    ------
    ContractError
        If the line holds one.
    """
    if b"\0" in bytes_line:
        raise ContractError([f"line {int_line} holds a NUL byte"])


@type_checker
def _require_width(bytes_line: bytes, *, int_line: int, int_separators: int) -> None:
    """Refuse a line with another number of fields than the header.

    Parameters
    ----------
    bytes_line : bytes
        The line.
    int_line : int
        Its number.
    int_separators : int
        Separators in the header.

    Raises
    ------
    ContractError
        If the count differs.
    """
    if bytes_line.count(b";") != int_separators:
        raise ContractError([f"line {int_line} is not {int_separators + 1} fields wide"])


@type_checker
def _scan_only_member(cls_zip: zipfile.ZipFile) -> tuple[str, int, bytes]:
    """Check every line of the archive's only member.

    Parameters
    ----------
    cls_zip : zipfile.ZipFile
        The open archive.

    Returns
    -------
    tuple of (str, int, bytes)
        The member's name, its number of lines (the header included) and its last line.

    Raises
    ------
    ContractError
        If there is not exactly one member, or a line is not UTF-8, holds a NUL byte or has
        another number of ``;`` than the header.
    """
    str_name = _require_single_file(cls_zip.namelist())
    with cls_zip.open(str_name) as file_member:
        int_line = 1
        bytes_line = file_member.readline()
        _check_utf8(bytes_line, int_line=int_line)
        int_separators = bytes_line.count(b";")
        for int_line, bytes_line in enumerate(file_member, start=2):
            _check_line(bytes_line, int_line=int_line, int_separators=int_separators)
    return str_name, int_line, bytes_line


@type_checker
def _check_line(bytes_line: bytes, *, int_line: int, int_separators: int) -> None:
    """Check one data line: encoding, no NUL, header width.

    A file has millions of lines, so an ASCII line with no NUL and the right width costs this
    one call; only the others are examined check by check.

    Parameters
    ----------
    bytes_line : bytes
        The line.
    int_line : int
        Its number.
    int_separators : int
        Separators in the header.
    """
    if not bytes_line.isascii() or b"\0" in bytes_line or bytes_line.count(b";") != int_separators:
        _examine_line(bytes_line, int_line=int_line, int_separators=int_separators)


@type_checker
def _examine_line(bytes_line: bytes, *, int_line: int, int_separators: int) -> None:
    """Raise for the first fault of a line, if it has one.

    Parameters
    ----------
    bytes_line : bytes
        The line.
    int_line : int
        Its number.
    int_separators : int
        Separators in the header.
    """
    _check_utf8(bytes_line, int_line=int_line)
    _require_no_nul(bytes_line, int_line=int_line)
    _require_width(bytes_line, int_line=int_line, int_separators=int_separators)


@type_checker
def _require_trades(int_line: int) -> None:
    """Refuse a file that holds only its header.

    Parameters
    ----------
    int_line : int
        Number of the last line.

    Raises
    ------
    ContractError
        If the last line is the header.
    """
    if int_line == 1:
        raise ContractError(["the file holds no trade"])


@type_checker
def _require_whole_line(bytes_last: bytes, *, int_line: int) -> None:
    """Refuse a file cut inside its last line.

    Parameters
    ----------
    bytes_last : bytes
        The last line.
    int_line : int
        Its number.

    Raises
    ------
    ContractError
        If it has no newline.
    """
    if not bytes_last.endswith(b"\n"):
        raise ContractError([f"the file is cut inside line {int_line}"])


@type_checker
def _require_positive(rows_per_chunk: int) -> None:
    """Refuse a chunk size below one.

    Parameters
    ----------
    rows_per_chunk : int
        The size.

    Raises
    ------
    ValueError
        If it is not positive.
    """
    if rows_per_chunk < 1:
        raise ValueError(f"rows_per_chunk must be positive, got {rows_per_chunk}")


@type_checker
def _require_filled_values(df_raw: pd.DataFrame) -> None:
    """Refuse an empty date, price or quantity.

    Parameters
    ----------
    df_raw : pandas.DataFrame
        The chunk as read.

    Raises
    ------
    ContractError
        Naming the first column with an empty value.
    """
    tuple_needed = (*_DATE_COLUMNS, _PRICE_COLUMN, _QUANTITY_COLUMN)
    list_empty = [str_col for str_col in tuple_needed if df_raw[str_col].isna().any()]
    if list_empty:
        raise ContractError([f"{list_empty[0]} is empty on at least one trade"])


@type_checker
def _parse_chunk(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Parse dates and prices and apply the column types.

    Parameters
    ----------
    df_raw : pandas.DataFrame
        The chunk, every column filled where it has to be.

    Returns
    -------
    pandas.DataFrame
        The typed chunk.

    Raises
    ------
    ContractError
        If a value does not parse.
    """
    set_typed = {*_DATE_COLUMNS, _PRICE_COLUMN}
    dict_dtypes = {str_col: "str" for str_col in df_raw.columns if str_col not in set_typed}
    dict_dtypes[_QUANTITY_COLUMN] = "Int64"
    try:
        convert_columns(
            df_raw,
            list_cols=list(_DATE_COLUMNS),
            fn_convert=partial(_map_distinct, fn_parse=date.fromisoformat),
        )
        df_raw[_PRICE_COLUMN] = _map_distinct(df_raw[_PRICE_COLUMN], fn_parse=_parse_price)
        return apply_dtypes(df_raw, dict_dtypes=dict_dtypes, list_decimal_cols=[_PRICE_COLUMN])
    except (TypeError, ValueError, OverflowError) as err:
        raise ContractError([f"a value does not parse: {err}"]) from err


class _BaseTickByTickReader(IngestionReader):
    """Template-method base of the trade-by-trade readers.

    Parameters
    ----------
    date_ref : datetime.date
        The session.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded ZIP (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Retry schedule of the download; ``None`` keeps the downloader's default.

    Attributes
    ----------
    int_file_type : int
        The ``type`` query parameter of the file (set by the subclass).
    cls_contract : FileContract
        The columns the file must hold (set by the subclass).
    """

    int_file_type: int
    cls_contract: FileContract

    def __init__(
        self,
        date_ref: date,
        *,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        date_ref : datetime.date
            The session.
        path_raw : pathlib.Path, optional
            Directory in which to keep the downloaded ZIP.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Retry schedule of the download.
        """
        self.date_ref = date_ref
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def build_url(self) -> str:
        """Return the file's URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/tickercsv/<YYYY-MM-DD>?type=<int_file_type>``.
        """
        return f"{TICK_BY_TICK_DOWNLOAD_BASE}/{self.date_ref:%Y-%m-%d}?type={self.int_file_type}"

    def read(self) -> pd.DataFrame:
        """Return every trade of the session in one frame.

        A session takes several GB of memory this way; :meth:`iter_trades` does not.

        Returns
        -------
        pd.DataFrame
            One row per line of the file, provenance appended.

        Raises
        ------
        ContractError
            See :meth:`iter_trades`.
        OSError
            If the download fails, as it does (HTTP 404) for a day without a session.
        """
        return pd.concat(list(self.iter_trades()), ignore_index=True)

    def iter_trades(self, rows_per_chunk: int = _ROWS_PER_CHUNK) -> Iterator[pd.DataFrame]:
        """Stream the session's trades in bounded chunks, in file order.

        The file's structure is checked in full before the first chunk. A value that does not
        parse raises when its chunk is reached, so an exception voids the chunks already received.

        Parameters
        ----------
        rows_per_chunk : int, optional
            Most rows per frame (default 250,000).

        Yields
        ------
        pd.DataFrame
            Typed rows; every chunk of one call shares ``ingestion_run_id`` and ``updated_at``.

        Raises
        ------
        ContractError
            If the body is not a ZIP holding one complete text file of trades, a contract column
            is missing, a price, quantity or date is empty or does not parse, or the reference
            date is not the session asked for.
        ValueError
            If ``rows_per_chunk`` is not positive.
        OSError
            If the download fails, as it does (HTTP 404) for a day without a session.
        """
        _require_positive(rows_per_chunk)

        str_url = self.build_url()
        str_key = self.cls_contract.str_source_key
        with raw_workspace(self.path_raw) as path_dir:
            path_zip = http_downloader.downloader_for(self._cls_retry_policy)(
                str_url, path_dest=path_dir / f"{str_key}_{self.date_ref}.zip"
            )
            str_member = self._check_file(path_zip)
            str_hash = hash_artifact(path_zip)
            str_version = resolve_package_version(_DISTRIBUTION_NAME)
            tuple_run = None
            int_rows = 0
            with zipfile.ZipFile(path_zip) as cls_zip, cls_zip.open(str_member) as file_member:
                file_csv = cast(io.BufferedIOBase, file_member)
                for df_raw in iter_csv_chunks(file_csv, int_rows=rows_per_chunk):
                    df_out = stamp_provenance(
                        self._type_chunk(df_raw),
                        str_url=str_url,
                        cls_contract=self.cls_contract,
                        str_content_hash=str_hash,
                        str_package_version=str_version,
                    )
                    tuple_run = tuple_run or (
                        df_out["updated_at"].iloc[0],
                        df_out["ingestion_run_id"].iloc[0],
                    )
                    df_out["updated_at"] = tuple_run[0]
                    df_out["ingestion_run_id"] = pd.array([tuple_run[1]] * len(df_out), "string")
                    int_rows += len(df_out)
                    yield df_out
            self._cls_logger.log_message(
                f"{str_key}: {int_rows} trades from {str_url}", str_level="info"
            )

    @staticmethod
    def _check_file(path_zip: Path) -> str:
        """Check that the ZIP holds one complete text file and return its name.

        Parameters
        ----------
        path_zip : pathlib.Path
            The downloaded archive.

        Returns
        -------
        str
            The member's name.

        Raises
        ------
        ContractError
            If the archive does not open or is damaged, does not hold exactly one member, the
            text is not UTF-8 or holds a NUL byte, a line has another number of ``;`` than the
            header, the last line has no line break or there is no trade.
        """
        try:
            with zipfile.ZipFile(path_zip) as cls_zip:
                str_member, int_line, bytes_last = _scan_only_member(cls_zip)
        except (zipfile.BadZipFile, zlib.error, EOFError) as err:
            raise ContractError([f"not a complete ZIP: {err}"]) from err
        _require_trades(int_line)
        _require_whole_line(bytes_last, int_line=int_line)
        return str_member

    def _type_chunk(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        """Rename, check and type one chunk of text.

        Parameters
        ----------
        df_raw : pd.DataFrame
            Rows as text under the file's header.

        Returns
        -------
        pd.DataFrame
            The typed rows.

        Raises
        ------
        ContractError
            If a contract column is missing, a price, quantity or date is empty or does not
            parse, or the reference date is not :attr:`date_ref`.
        """
        df_raw.columns = [pascal_to_upper_snake(str_name) for str_name in df_raw.columns]
        require_contract(df_raw, cls_contract=self.cls_contract)
        _require_filled_values(df_raw)
        df_typed = _parse_chunk(df_raw)
        self._require_session(df_typed)
        return df_typed

    def _require_session(self, df_typed: pd.DataFrame) -> None:
        """Refuse trades of another session than the one asked for.

        Parameters
        ----------
        df_typed : pandas.DataFrame
            The typed chunk.

        Raises
        ------
        ContractError
            If any trade is of another date.
        """
        set_other = set(df_typed[_DATE_COLUMNS[0]].unique()) - {self.date_ref}
        if set_other:
            raise ContractError([f"asked for {self.date_ref}, got trades of {set_other}"])


@type_checker
def _map_distinct(series_text: pd.Series, *, fn_parse: Callable[[str], object]) -> pd.Series:
    """Parse each distinct text once, so equal cells share one object (millions of rows).

    Parameters
    ----------
    series_text : pd.Series
        A text column.
    fn_parse : Callable[[str], object]
        Parser of one value.

    Returns
    -------
    pd.Series
        The parsed column; a missing value stays missing.
    """
    dict_parsed = {str_value: fn_parse(str_value) for str_value in series_text.dropna().unique()}
    return series_text.map(dict_parsed)


@type_checker
def _parse_price(str_value: str) -> Decimal:
    """Parse a price with a decimal comma, exactly.

    Parameters
    ----------
    str_value : str
        E.g. ``-9,999``.

    Returns
    -------
    decimal.Decimal
        The value, at the source's own scale.

    Raises
    ------
    ValueError
        If the text is not such a number.
    """
    if not _RE_PRICE.fullmatch(str_value):
        raise ValueError(f"not a price: {str_value!r}")
    return Decimal(str_value.replace(",", "."))
