"""Robust tabular reading (Excel, CSV, JSON, or SQL) with dtype treatment and data contracts.

One reusable seam for turning a worksheet, a CSV, a JSON document, OR a SQL query into a
typed, validated DataFrame. File format is chosen by extension (``.csv`` → CSV with a
configurable delimiter; ``.json`` → a JSON array of records; otherwise Excel). Capabilities:

- :func:`read_table` — reads a **file**, **always** enforces its contract (raising
  :class:`ContractError` on violation), and applies explicit column types via
  :func:`utils.dtypes.apply_dtypes` (never trusting pandas' inference).
- :func:`read_query` — the **SQL** sibling: runs a parameterized query against an
  already-open DB-API connection and shares the same mandatory contract + dtype tail. The
  seam never opens connections (that stays a controller/boundary concern).
- :func:`find_file_problems` — validates a file against a contract and returns problems
  **without raising** (the boundary uses it to abort, skip, or notify).
- :class:`FileContract` — declares the columns a file must have and the columns that must
  hold valid CNPJs (a coercible-type check).

Bare ``pd.read_*`` is banned project-wide (ruff ``TID251``); this seam (and tests) is the one
exempt place, so every read funnels through a contract + dtype check. Projects keep their
concrete contract instances next to their models (or in ``config/contracts/``); the machinery
here stays domain-agnostic.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
import csv
from dataclasses import dataclass
import io
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

import pandas as pd

from opendata_b3._internal.utils.br_identifiers import is_valid_cnpj, unmask_cnpj
from opendata_b3._internal.utils.dtypes import apply_dtypes


# pandas' default missing list turns real text (``NA``, ``N/A``, ``null``, ``None``) into NaN
# even with ``dtype="str"``. B3 codes and names can be any of these, so only an empty field is
# missing.
_ONLY_EMPTY_IS_NA: dict[str, object] = {"keep_default_na": False, "na_values": [""]}


# Runtime type-checking engine — layout-agnostic (utils.typing in MVC, chassis.typing in
# DDD; always injected, just at different paths). mypy reads the single TYPE_CHECKING
# import (no redefinition); at runtime the try/except picks whichever layout shipped.
if TYPE_CHECKING:
    from opendata_b3._internal.utils.typing import TypeChecker, type_checker
else:
    try:
        from opendata_b3._internal.utils.typing import TypeChecker, type_checker
    except ModuleNotFoundError:  # DDD ships the engine as chassis.typing
        from opendata_b3._internal.utils.typing import TypeChecker, type_checker


@dataclass(frozen=True)
class FileContract(metaclass=TypeChecker):
    """The required shape of one input file.

    Parameters
    ----------
    str_name : str
        Human-readable file label (used in logs and notifications).
    str_source_key : str
        Source key used to route notifications (e.g. ``"cadastro"``).
    tuple_required : tuple of str
        Columns that must be present.
    tuple_cnpj_cols : tuple of str
        Columns that must hold at least one valid CNPJ (coercible-type check).
    bool_full_column : bool, optional
        Whether ``tuple_required`` lists the source's **complete** published header (default
        ``False``). ``tuple_required`` means "the file must contain **at least** these", so a
        contract is either a deliberate **subset** (require the keys, let the rest flow through as
        typed text) or **full-column** (generated from the whole header).
        It is a declaration only: nothing reads it, at run time or in ``bin/``. In a source read by
        its header, a missing required column raises :class:`ContractError` and an added one flows
        through, unreported. An XML reader builds its columns from configured paths instead, so an
        added element does not reach the frame. Keep the default ``False`` unless the contract was
        pinned to the full header.

    Attributes
    ----------
    PROVENANCE_COLUMNS : tuple of str
        The fixed provenance columns appended to every ingested frame by
        :func:`utils.provenance.stamp_provenance`. They describe the full output shape
        (:attr:`output_columns`) but are **not** in ``tuple_required`` — that validates the
        *source* artifact, which never carries them, so the stamp is applied *after* the
        contract check.
    """

    str_name: str
    str_source_key: str
    tuple_required: tuple[str, ...]
    tuple_cnpj_cols: tuple[str, ...]
    bool_full_column: bool = False

    PROVENANCE_COLUMNS: ClassVar[tuple[str, ...]] = (
        "url",
        "updated_at",
        "source_key",
        "package_version",
        "ingestion_run_id",
        "content_hash",
    )

    @property
    def output_columns(self) -> tuple[str, ...]:
        """The full output shape: source-required columns then provenance columns.

        Returns
        -------
        tuple of str
            ``tuple_required + PROVENANCE_COLUMNS`` — what a stamped, ingested frame holds.
        """
        return self.tuple_required + self.PROVENANCE_COLUMNS


class ContractError(Exception, metaclass=TypeChecker):
    """Raised when a strictly-read file/query violates its data contract.

    Parameters
    ----------
    list_problems : list of str
        The problem messages describing the violations.
    """

    def __init__(self, list_problems: list[str]) -> None:
        """Keep the problems and join them into the exception message.

        Parameters
        ----------
        list_problems : list of str
            The problem messages describing the violations.
        """
        self.list_problems = list_problems
        super().__init__("; ".join(list_problems))


@dataclass(frozen=True)
class RawLayout(metaclass=TypeChecker):
    """How a CSV or Excel file is laid out, for :func:`read_table`.

    Parameters
    ----------
    str_csv_sep : str, optional
        CSV delimiter (default ``";"``); ignored otherwise.
    list_columns : sequence of str, optional
        CSV only: read **headerless** and assign these names in order. Ignored otherwise.
    str_encoding : str, optional
        CSV only: text encoding (default ``"utf-8-sig"`` so a leading BOM never corrupts the
        first cell). Pass ``"ISO-8859-1"`` for Latin-1 exports. Ignored otherwise.
    int_header_row : int, optional
        Excel only: zero-based header-row index (default ``0``). Ignored otherwise.
    int_csv_quoting : int, optional
        CSV only: the :mod:`csv` quoting constant passed to the reader (default
        ``csv.QUOTE_MINIMAL``, pandas' own default). Pass ``csv.QUOTE_NONE`` for external
        ``;``-delimited regulatory dumps (e.g. CVM open data), where an upstream submitter's
        stray ``"`` is literal text, not a field wrapper — the default engine would swallow the
        delimiter and shift subsequent columns, corrupting the parse. Ignored otherwise.
    """

    str_csv_sep: str = ";"
    list_columns: Sequence[str] | None = None
    str_encoding: str = "utf-8-sig"
    int_header_row: int = 0
    int_csv_quoting: int = csv.QUOTE_MINIMAL


@type_checker
def read_table(
    path_file: Path,
    *,
    str_sheet: str,
    dict_dtypes: dict[str, str],
    cls_contract: FileContract,
    list_date_cols: Sequence[str] | None = None,
    list_decimal_cols: Sequence[str] | None = None,
    cls_layout: RawLayout | None = None,
) -> pd.DataFrame:
    """Read a file (Excel/CSV/JSON) into a typed, contract-validated DataFrame.

    The file is **read as raw text** (``dtype="str"``) and :func:`utils.dtypes.apply_dtypes`
    does all coercion — never pandas' inference, which would truncate a money decimal or drop a
    code's leading zeros irrecoverably before typing.

    In CSV and Excel only an **empty field** becomes missing; literal text such as ``NA``,
    ``N/A`` or ``null`` is kept as a value. JSON keeps pandas' own handling.

    The data contract is **mandatory**: the file is always validated first and
    :class:`ContractError` is raised on any violation, before types are applied. A read that
    legitimately constrains nothing still declares intent by passing an empty contract
    (``FileContract(name, key, (), ())``).

    Parameters
    ----------
    path_file : pathlib.Path
        Path to the workbook, CSV, or JSON. The extension selects the reader.
    str_sheet : str
        Worksheet name (used for Excel; ignored for CSV/JSON). ``""`` reads the first sheet.
    dict_dtypes : dict of {str: str}
        Column→dtype mapping enforced via :func:`utils.dtypes.apply_dtypes`.
    cls_contract : FileContract
        The contract the file must satisfy (required).
    list_date_cols : sequence of str, optional
        Columns coerced to ``datetime.date``.
    list_decimal_cols : sequence of str, optional
        Columns coerced to exact :class:`decimal.Decimal`. Use this for money and any other
        value whose fractional part carries meaning: a binary float dtype would destroy the
        source's exact value irreversibly and silently.
    cls_layout : RawLayout, optional
        How a CSV or Excel file is laid out; the defaults of :class:`RawLayout` when omitted.

    Returns
    -------
    pd.DataFrame
        The rows with the declared types applied.

    Raises
    ------
    ContractError
        When the file violates ``cls_contract``.

    Notes
    -----
    The file is always read as text, never with pandas' type inference: a zero-padded code
    loses its leading zeros and a money decimal its trailing zeros *before* typing, and
    ``apply_dtypes`` cannot recover them afterwards. Reading as text is lossless — the
    declared dtype then coerces the exact source text.
    """
    cls_raw = cls_layout or RawLayout()
    df_raw = _read_raw(
        path_file,
        str_sheet=str_sheet,
        str_dtype="str",
        str_csv_sep=cls_raw.str_csv_sep,
        list_columns=cls_raw.list_columns,
        str_encoding=cls_raw.str_encoding,
        int_header_row=cls_raw.int_header_row,
        int_csv_quoting=cls_raw.int_csv_quoting,
    )
    return _finalize(
        df_raw,
        dict_dtypes=dict_dtypes,
        list_date_cols=list_date_cols,
        cls_contract=cls_contract,
        list_decimal_cols=list_decimal_cols,
    )


@type_checker
def read_query(
    cls_connection: object,  # opaque DB-API connection; any driver's object is valid
    *,
    str_sql: str,
    dict_dtypes: dict[str, str],
    cls_contract: FileContract,
    list_params: Sequence[object] | None = None,
    list_date_cols: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Run a parameterized SQL query into a typed, contract-validated DataFrame.

    The SQL sibling of :func:`read_table`: it shares the same mandatory contract check +
    :func:`utils.dtypes.apply_dtypes` tail so file and DB reads cannot diverge. The connection
    is **passed in already open** (the seam never opens connections — that is a
    controller/boundary concern); queries are parameterized, never string-interpolated.

    Parameters
    ----------
    cls_connection : object
        An open DB-API 2.0 connection (e.g. from ``config.connection_db.build_connection``).
        Opaque by design — any driver's connection object is accepted.
    str_sql : str
        The SQL query, with ``?``/``%s`` placeholders for any parameters.
    dict_dtypes : dict of {str: str}
        Column→dtype mapping enforced via :func:`utils.dtypes.apply_dtypes`.
    cls_contract : FileContract
        The contract the result must satisfy (required).
    list_params : sequence, optional
        Bound query parameters passed to :func:`pandas.read_sql_query`.
    list_date_cols : sequence of str, optional
        Columns coerced to ``datetime.date``.

    Returns
    -------
    pd.DataFrame
        The query rows with the declared types applied.

    Raises
    ------
    ContractError
        When the result violates ``cls_contract``.
    """
    df_raw = pd.read_sql_query(str_sql, cls_connection, params=list_params)
    return _finalize(
        df_raw, dict_dtypes=dict_dtypes, list_date_cols=list_date_cols, cls_contract=cls_contract
    )


@type_checker
def find_file_problems(
    cls_contract: FileContract, *, path_file: Path, str_sheet: str, str_csv_sep: str = ";"
) -> list[str]:
    """Validate a file against its contract; return problems (never raises).

    Parameters
    ----------
    cls_contract : FileContract
        The contract to validate against.
    path_file : pathlib.Path
        The file to read (Excel or CSV).
    str_sheet : str
        Worksheet name (used for Excel; ignored for CSV).
    str_csv_sep : str, optional
        CSV delimiter (default ``";"``); ignored for Excel.

    Returns
    -------
    list of str
        One message per problem found; empty when the file is sound.

    Raises
    ------
    FileNotFoundError
        If the file does not exist (raised by the reader).
    """
    df_raw = _read_raw(path_file, str_sheet=str_sheet, str_dtype="str", str_csv_sep=str_csv_sep)
    return find_contract_problems(df_raw, cls_contract=cls_contract)


@type_checker
def _has_valid_cnpj(series_values: pd.Series) -> bool:
    """Return whether a column holds at least one valid CNPJ.

    Parameters
    ----------
    series_values : pandas.Series
        The column.

    Returns
    -------
    bool
        ``True`` when any value is a valid CNPJ.
    """
    series_valid = series_values.astype(str).map(lambda v: is_valid_cnpj(unmask_cnpj(v)))
    return bool(series_valid.any())


@type_checker
def find_contract_problems(df_input: pd.DataFrame, *, cls_contract: FileContract) -> list[str]:
    """Return the contract problems of an already-read frame (never raises).

    Parameters
    ----------
    df_input : pd.DataFrame
        The frame to validate (raw, as read).
    cls_contract : FileContract
        The contract to validate against.

    Returns
    -------
    list of str
        Missing required columns and CNPJ columns holding no valid CNPJ.
    """
    list_missing = [
        f"Required column missing in '{cls_contract.str_name}': '{str_col}'"
        for str_col in cls_contract.tuple_required
        if str_col not in df_input.columns
    ]
    list_invalid = [
        f"Column '{str_col}' in '{cls_contract.str_name}' holds no valid CNPJ "
        f"(unexpected data type)"
        for str_col in cls_contract.tuple_cnpj_cols
        if str_col in df_input.columns and not _has_valid_cnpj(df_input[str_col])
    ]
    return list_missing + list_invalid


@type_checker
def require_contract(df_input: pd.DataFrame, *, cls_contract: FileContract) -> None:
    """Refuse a frame that violates its contract.

    Parameters
    ----------
    df_input : pandas.DataFrame
        The frame.
    cls_contract : FileContract
        The contract.

    Raises
    ------
    ContractError
        With every problem :func:`find_contract_problems` reports.
    """
    list_problems = find_contract_problems(df_input, cls_contract=cls_contract)
    if list_problems:
        raise ContractError(list_problems)


@type_checker
def list_workbook_sheets(path_file: Path) -> list[str]:
    """Return every sheet name of an ``.xlsx`` workbook, chart sheets included.

    Parameters
    ----------
    path_file : pathlib.Path
        The workbook.

    Returns
    -------
    list of str
        The names, in workbook order.
    """
    with pd.ExcelFile(path_file, engine="openpyxl") as cls_excel:
        return list(cls_excel.book.sheetnames)


@type_checker
def _pick_known_sheet(
    path_file: Path, *, list_sheets: list[str], tuple_known_names: tuple[str, ...]
) -> str:
    """Return the first known name the workbook holds, ignoring case.

    Parameters
    ----------
    path_file : pathlib.Path
        The workbook, for the error message.
    list_sheets : list of str
        Its sheets.
    tuple_known_names : tuple of str
        Accepted names, in order of preference.

    Returns
    -------
    str
        The sheet, spelled as the workbook spells it.

    Raises
    ------
    ContractError
        If none is present.
    """
    dict_by_lower = {s.casefold(): s for s in list_sheets}
    iter_matches = (dict_by_lower.get(str_known.casefold()) for str_known in tuple_known_names)
    str_match = next((match for match in iter_matches if match is not None), None)
    if str_match is None:
        raise ContractError(
            [
                f"{path_file.name}: multiple sheets {list_sheets} and none with a known name "
                f"{list(tuple_known_names)}"
            ]
        )
    return str_match


@type_checker
def _choose_sheet(
    path_file: Path, *, list_sheets: list[str], tuple_known_names: tuple[str, ...]
) -> str:
    """Return the only sheet, or the first known one among several.

    Parameters
    ----------
    path_file : pathlib.Path
        The workbook.
    list_sheets : list of str
        Its sheets.
    tuple_known_names : tuple of str
        Accepted names, in order of preference.

    Returns
    -------
    str
        The sheet to read.
    """
    if len(list_sheets) == 1:
        return list_sheets[0]
    return _pick_known_sheet(
        path_file, list_sheets=list_sheets, tuple_known_names=tuple_known_names
    )


@type_checker
def resolve_sheet_name(path_file: Path, *, tuple_known_names: tuple[str, ...]) -> str:
    """Resolve which worksheet to read from a workbook whose sheet name varies by source.

    A **single-sheet** workbook uses that one sheet (whatever its name); a **multi-sheet**
    workbook uses the first sheet whose name matches one of ``tuple_known_names``
    (case-insensitive). A multi-sheet workbook with **no** known name raises
    :class:`ContractError`, so the caller treats the file as invalid rather than silently
    reading the wrong sheet. Non-Excel files have no sheet concept and return ``""``.

    Parameters
    ----------
    path_file : pathlib.Path
        The workbook to inspect.
    tuple_known_names : tuple of str
        Accepted sheet names, in priority order (matched case-insensitively).

    Returns
    -------
    str
        The sheet name to read (``""`` for non-Excel files).

    Raises
    ------
    ContractError
        When the workbook has multiple sheets and none matches ``tuple_known_names``.
    """
    if path_file.suffix.lower() not in {".xlsx", ".xls", ".xlsm"}:
        return ""
    with pd.ExcelFile(path_file) as cls_excel:
        list_sheets = [str(s) for s in cls_excel.sheet_names]
    return _choose_sheet(path_file, list_sheets=list_sheets, tuple_known_names=tuple_known_names)


@type_checker
def _finalize(
    df_raw: pd.DataFrame,
    *,
    dict_dtypes: dict[str, str],
    list_date_cols: Sequence[str] | None,
    cls_contract: FileContract,
    list_decimal_cols: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Enforce the contract then apply declared types (shared, mandatory read tail).

    Parameters
    ----------
    df_raw : pd.DataFrame
        The frame as read (file or query), before validation or typing.
    dict_dtypes : dict of {str: str}
        Column→dtype mapping enforced via :func:`utils.dtypes.apply_dtypes`.
    list_date_cols : sequence of str | None
        Columns coerced to ``datetime.date``.
    cls_contract : FileContract
        The contract validated before typing.
    list_decimal_cols : sequence of str | None
        Columns coerced to exact ``Decimal`` — money and any other value whose fractional
        part carries meaning, which must never round-trip through a binary float.

    Returns
    -------
    pd.DataFrame
        The rows with the declared types applied.

    Raises
    ------
    ContractError
        When the frame violates ``cls_contract``.
    """
    list_problems = find_contract_problems(df_raw, cls_contract=cls_contract)
    if list_problems:
        raise ContractError(list_problems)
    return apply_dtypes(
        df_raw,
        dict_dtypes=dict_dtypes,
        list_date_cols=list_date_cols,
        list_decimal_cols=list_decimal_cols,
    )


@type_checker
def _require_file(path_file: Path) -> None:
    """Refuse a path that does not exist.

    Parameters
    ----------
    path_file : pathlib.Path
        The path.

    Raises
    ------
    FileNotFoundError
        If nothing is there.
    """
    if not path_file.exists():
        raise FileNotFoundError(f"File not found: {path_file}")


@type_checker
def _read_non_csv(
    path_file: Path, *, str_sheet: str, str_dtype: str | None, int_header_row: int
) -> pd.DataFrame:
    """Read a JSON or Excel file.

    An empty sheet name means "the first worksheet, whatever it is named": external files arrive
    with locale-dependent default sheet names such as Planilha1 or Sheet1, so the first sheet is
    read by position rather than by a guessed name.

    Parameters
    ----------
    path_file : pathlib.Path
        The file.
    str_sheet : str
        The Excel sheet.
    str_dtype : str or None
        Dtype of every column.
    int_header_row : int
        Excel header row.

    Returns
    -------
    pandas.DataFrame
        The frame as read.
    """
    if path_file.suffix.lower() == ".json":
        df_json = pd.read_json(path_file)
        return df_json.astype(str_dtype) if str_dtype is not None else df_json
    return pd.read_excel(
        path_file,
        sheet_name=str_sheet or 0,
        dtype=str_dtype,
        header=int_header_row,
        **_ONLY_EMPTY_IS_NA,
    )


@type_checker
def _read_raw(
    path_file: Path,
    *,
    str_sheet: str,
    str_dtype: str | None,
    str_csv_sep: str,
    list_columns: Sequence[str] | None = None,
    str_encoding: str = "utf-8-sig",
    int_header_row: int = 0,
    int_csv_quoting: int = csv.QUOTE_MINIMAL,
) -> pd.DataFrame:
    """Read a file into a raw DataFrame, dispatching by extension (CSV, JSON, or Excel).

    Parameters
    ----------
    path_file : pathlib.Path
        The file to read.
    str_sheet : str
        Worksheet name (Excel only; ignored for CSV and JSON).
    str_dtype : str | None
        Optional dtype applied to every column on read (e.g. ``"str"`` for validation);
        ``None`` lets the reader infer (types are applied afterwards).
    str_csv_sep : str
        CSV delimiter (ignored for Excel and JSON).
    list_columns : sequence of str, optional
        CSV only: when given, read headerless and assign these column names.
    str_encoding : str, optional
        CSV text encoding (default ``"utf-8-sig"`` so a leading BOM never corrupts the first
        cell); pass ``"ISO-8859-1"`` for Latin-1 exports.
    int_header_row : int, optional
        Excel header-row index (default ``0``). Ignored for CSV/JSON.
    int_csv_quoting : int, optional
        CSV :mod:`csv` quoting constant (default ``csv.QUOTE_MINIMAL``). ``csv.QUOTE_NONE``
        treats a stray ``"`` as literal text — correct for ``;``-delimited regulatory dumps.

    Returns
    -------
    pd.DataFrame
        The raw rows as read.

    Raises
    ------
    FileNotFoundError
        If ``path_file`` does not exist (fail fast at the read boundary).
    """
    _require_file(path_file)
    if path_file.suffix.lower() == ".csv":
        dict_header = {} if list_columns is None else {"header": None, "names": list(list_columns)}
        return pd.read_csv(
            path_file,
            dtype=str_dtype,
            sep=str_csv_sep,
            encoding=str_encoding,
            quoting=int_csv_quoting,
            **dict_header,
            **_ONLY_EMPTY_IS_NA,
        )
    return _read_non_csv(
        path_file, str_sheet=str_sheet, str_dtype=str_dtype, int_header_row=int_header_row
    )


@type_checker
def iter_csv_chunks(
    file_csv: io.BufferedIOBase, *, int_rows: int, str_csv_sep: str = ";"
) -> Iterator[pd.DataFrame]:
    """Stream an open UTF-8 CSV as raw-text frames of at most ``int_rows`` rows.

    The bounded-memory sibling of :func:`read_table` for files too large to hold as text: it
    neither types nor checks a contract, so the caller applies both to each chunk. Quotes are
    literal text (a stray one never swallows the next lines) and only an empty field is missing.
    A short row is padded with missing values, so a caller that must refuse one checks the line
    widths itself.

    Parameters
    ----------
    file_csv : io.BufferedIOBase
        The open binary file, such as a ZIP member.
    int_rows : int
        Rows per frame.
    str_csv_sep : str, optional
        CSV delimiter (default ``";"``).

    Yields
    ------
    pd.DataFrame
        The next rows as text.
    """
    with pd.read_csv(
        file_csv,
        dtype="str",
        sep=str_csv_sep,
        encoding="utf-8",
        quoting=csv.QUOTE_NONE,
        chunksize=int_rows,
        **_ONLY_EMPTY_IS_NA,
    ) as cls_chunks:
        yield from cls_chunks
