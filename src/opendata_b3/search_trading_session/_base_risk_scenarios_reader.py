"""Shared lifecycle of the Pesquisa por Pregão risk-scenario readers, by HTTP byte range.

B3 publishes the curve, spot and surface risk scenarios as one ZIP each, with one member per
primitive risk factor. A concrete reader declares only its URL, contract and decimal columns
(:class:`RiskScenariosSpec`); listing the factors, reading day 0 and streaming the scenarios are
the same for the three. Download only; no disk cache.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
import hashlib
import itertools
from operator import itemgetter
from pathlib import Path
import re
import sys
from typing import ClassVar, NoReturn
from urllib import error
import zipfile

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils.dtypes import apply_dtypes, convert_columns
from opendata_b3._internal.utils.http_downloader import download_file, url_filename
from opendata_b3._internal.utils.provenance import resolve_package_version, stamp_provenance
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.remote_zip import RemoteZipMember, iter_member, list_members
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    FileContract,
    RawLayout,
    read_table,
    require_contract,
)
from opendata_b3._internal.utils.typing import TypeChecker, type_checker
from opendata_b3.search_trading_session.primitive_risk_factors import PrimitiveRiskFactorsReader


_DISTRIBUTION_NAME = "opendata-b3"
_RE_MEMBER = re.compile(r"_FPR_(\d+)\.txt$")
_FP_TIMEOUT_S = 300
_FP_RETRY_POLICY = RetryPolicy(int_max_attempts=3, float_base_wait_s=5.0)
_ON_FP_ERROR = frozenset({"null", "raise"})
_FP_LOOKUP_ERRORS = (OSError, ValueError, ContractError, zipfile.BadZipFile, LookupError)
_WORKERS = 4
_DAY0 = "0"
_BODY_TYPE = "02"
_HEADER_TYPE = "01"
_IDX_SCENARIO = 2
_IDX_DAY = 4


@dataclass(frozen=True)
class RiskScenariosSpec(metaclass=TypeChecker):
    """What one scenario file differs from the others in.

    Attributes
    ----------
    str_url_base : str
        URL of the daily ZIP without the ``yymmdd`` date and the extension.
    cls_contract : FileContract
        ``DATA`` of the header record followed by the fields of a body record.
    tuple_decimal_cols : tuple of str
        Columns published with a decimal comma.
    """

    str_url_base: str
    cls_contract: FileContract
    tuple_decimal_cols: tuple[str, ...]

    @property
    def tuple_columns(self) -> tuple[str, ...]:
        """Columns of a body record, in file order."""
        return self.cls_contract.tuple_required[1:]

    @property
    def dict_dtypes(self) -> dict[str, str]:
        """Dtype of every body column that is not a decimal: ``TIPO`` text, the rest integers."""
        dict_types = dict.fromkeys(self.tuple_columns, "Int64") | {"TIPO": "string"}
        return {
            str_col: str_type
            for str_col, str_type in dict_types.items()
            if str_col not in self.tuple_decimal_cols
        }


@type_checker
def _fpr_id(str_member: str) -> int | None:
    """Return the factor id in a member name, or ``None`` if it is not a factor member.

    Parameters
    ----------
    str_member : str
        A ZIP member file name.

    Returns
    -------
    int or None
        The factor id, or ``None`` when the name is not a factor member.
    """
    cls_match = _RE_MEMBER.search(str_member)
    return int(cls_match.group(1)) if cls_match else None


@type_checker
def _iter_lines(chunks: Iterator[bytes]) -> Iterator[str]:
    """Re-assemble decoded chunks into complete lines, split on newlines across boundaries.

    Parameters
    ----------
    chunks : collections.abc.Iterator of bytes
        The member's bytes.

    Yields
    ------
    str
        One line at a time.
    """
    str_tail = ""
    for bytes_chunk in chunks:
        list_parts = (str_tail + bytes_chunk.decode("latin-1")).split("\n")
        str_tail = list_parts.pop()
        yield from list_parts
    yield from filter(None, (str_tail,))


@type_checker
def _header_date(iter_lines: Iterator[str], *, str_name: str) -> str:
    """Consume the ``01`` header and return its date as ISO.

    Parameters
    ----------
    iter_lines : collections.abc.Iterator of str
        The member's lines.
    str_name : str
        The contract's name, for the error message.

    Returns
    -------
    str
        The ISO date.

    Raises
    ------
    ValueError
        If the first line is not the header.
    """
    list_head = next(iter_lines, "").split(";")
    if len(list_head) != 2 or list_head[0] != _HEADER_TYPE:  # noqa: PLR2004
        raise ValueError(f"{str_name} member: first line is not a 01 header")
    return pd.to_datetime(list_head[1], format="%d/%m/%Y").date().isoformat()


@type_checker
def _refuse_record(str_line: str, *, str_name: str) -> NoReturn:
    """Refuse a line that is not a ``02`` body record.

    Parameters
    ----------
    str_line : str
        The line.
    str_name : str
        The contract's name, for the error message.

    Raises
    ------
    ValueError
        Always.
    """
    raise ValueError(f"{str_name}: malformed record {str_line[:60]!r}")


@type_checker
def _open_rows(
    chunks: Iterator[bytes], *, cls_spec: RiskScenariosSpec
) -> tuple[str, Iterator[list[str]]]:
    """Read the ``01`` header record and return ``(iso_date, body_rows)`` lazily.

    Parameters
    ----------
    chunks : Iterator[bytes]
        Decompressed member chunks.
    cls_spec : RiskScenariosSpec
        The file being read.

    Returns
    -------
    tuple of (str, Iterator of list of str)
        The header date (ISO) and an iterator over the ``02`` records' fields.

    Raises
    ------
    ValueError
        If the first line is not a ``01`` header or a body record is malformed.
    """
    iter_lines = (s.removesuffix("\r") for s in _iter_lines(chunks))
    str_name = cls_spec.cls_contract.str_name
    str_iso = _header_date(iter_lines, str_name=str_name)
    int_fields = len(cls_spec.tuple_columns)
    iter_split = ((s, s.split(";")) for s in filter(str.strip, iter_lines))
    return str_iso, (
        list_fields
        if list_fields[0] == _BODY_TYPE and len(list_fields) == int_fields
        else _refuse_record(str_line, str_name=str_name)
        for str_line, list_fields in iter_split
    )


@type_checker
def _typed_frame(
    list_rows: list[list[str]], *, str_date: str, cls_spec: RiskScenariosSpec
) -> pd.DataFrame:
    """Build the contract-validated, typed frame of body rows (decimal commas become exact).

    Parameters
    ----------
    list_rows : list of list of str
        The body records' fields.
    str_date : str
        The session date (ISO), inserted as the ``DATA`` column.
    cls_spec : RiskScenariosSpec
        The file being read.

    Returns
    -------
    pd.DataFrame
        The typed frame, validated against the file's contract.

    Raises
    ------
    ContractError
        If the rows break the file contract.
    """
    df_raw = pd.DataFrame(list_rows, columns=list(cls_spec.tuple_columns), dtype="string")
    convert_columns(
        df_raw,
        list_cols=list(cls_spec.tuple_decimal_cols),
        fn_convert=lambda series: series.str.replace(",", ".", regex=False),
    )
    df_raw.insert(0, "DATA", str_date)
    require_contract(df_raw, cls_contract=cls_spec.cls_contract)
    return apply_dtypes(
        df_raw,
        dict_dtypes=cls_spec.dict_dtypes,
        list_date_cols=["DATA"],
        list_decimal_cols=cls_spec.tuple_decimal_cols,
    )


@type_checker
def _causes(cls_err: BaseException | None) -> Iterator[BaseException]:
    """Iterate an exception and everything it was raised from.

    Parameters
    ----------
    cls_err : BaseException or None
        The outermost failure.

    Yields
    ------
    BaseException
        Each link of the chain.
    """
    while cls_err is not None:
        yield cls_err
        cls_err = cls_err.__cause__


@type_checker
def _is_timeout_error(cls_err: BaseException) -> bool:
    """Return whether one failure is a timeout, directly or as a URL error's reason.

    Parameters
    ----------
    cls_err : BaseException
        The failure.

    Returns
    -------
    bool
        ``True`` for a timeout.
    """
    return isinstance(cls_err, TimeoutError) or (
        isinstance(cls_err, error.URLError) and isinstance(cls_err.reason, TimeoutError)
    )


@type_checker
def _is_timeout(cls_err: BaseException | None) -> bool:
    """Tell whether an error, or any error it was raised from, is a timeout by type.

    ``download_file`` wraps a connect timeout as ``OSError`` raised from a ``URLError`` whose
    ``reason`` is the ``TimeoutError`` (``socket.timeout`` is that same class since 3.10); a
    read timeout surfaces as the bare ``TimeoutError``. Both are found by walking ``__cause__``.

    Parameters
    ----------
    cls_err : BaseException or None
        The error to inspect; ``None`` is never a timeout.

    Returns
    -------
    bool
        True when the error or any error in its ``__cause__`` chain is a timeout.
    """
    return any(map(_is_timeout_error, _causes(cls_err)))


@type_checker
def _fp_status(cls_err: Exception) -> str:
    """Map a name-lookup failure to its ``NAME_STATUS`` code.

    Parameters
    ----------
    cls_err : Exception
        The failure raised by the ``FP`` name lookup.

    Returns
    -------
    str
        ``FP_TIMEOUT``, ``FP_HTTP_ERROR`` or ``FP_PARSE_ERROR``.
    """
    if _is_timeout(cls_err):
        return "FP_TIMEOUT"
    return "FP_HTTP_ERROR" if isinstance(cls_err, OSError) else "FP_PARSE_ERROR"


@type_checker
def _stamp_chunk(
    df_chunk: pd.DataFrame,
    *,
    str_url: str,
    str_member: str,
    cls_run: pd.Series | None,
    cls_contract: FileContract,
) -> tuple[pd.DataFrame, pd.Series]:
    """Stamp a streamed chunk with URL, member and collection time (no content hash).

    The hash of a member is unknown until its stream ends, so ``content_hash`` is null. The first
    chunk's ``updated_at`` and ``ingestion_run_id`` are handed back and reused by the later ones,
    so every chunk of one :meth:`_BaseRiskScenariosReader.iter_scenarios` call shares them.

    Parameters
    ----------
    df_chunk : pd.DataFrame
        A typed, contract-checked chunk.
    str_url : str
        The ZIP's URL.
    str_member : str
        The ZIP member the rows came from.
    cls_run : pd.Series or None
        ``updated_at`` and ``ingestion_run_id`` of the first chunk; ``None`` for the first.
    cls_contract : FileContract
        The file's contract.

    Returns
    -------
    tuple of (pd.DataFrame, pd.Series)
        The stamped chunk (with a ``member`` column) and the run values to reuse.
    """
    df_out = stamp_provenance(
        df_chunk,
        str_url=str_url,
        cls_contract=cls_contract,
        str_content_hash="",
        str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
    )
    if cls_run is None:
        cls_run = df_out.iloc[0][["updated_at", "ingestion_run_id"]]
    df_out["updated_at"] = pd.Series(
        [cls_run["updated_at"]] * len(df_out), index=df_out.index, dtype="datetime64[ns, UTC]"
    )
    df_out["ingestion_run_id"] = pd.array([cls_run["ingestion_run_id"]] * len(df_out), "string")
    df_out["content_hash"] = pd.array([pd.NA] * len(df_out), dtype="string")
    df_out["member"] = pd.array([str_member] * len(df_out), dtype="string")
    return df_out, cls_run


@type_checker
def _first_scenario_of_day0(iter_rows: Iterator[list[str]]) -> list[list[str]]:
    """Return the rows of the first scenario of day 0, reading no further than it needs.

    Parameters
    ----------
    iter_rows : collections.abc.Iterator of list of str
        The body records.

    Returns
    -------
    list of list of str
        Their fields.
    """
    iter_day0 = itertools.takewhile(lambda row: row[_IDX_DAY] == _DAY0, iter_rows)
    iter_groups = itertools.groupby(iter_day0, key=itemgetter(_IDX_SCENARIO))
    return list(next(iter_groups, ("", iter(())))[1])


class _RunStamper(metaclass=TypeChecker):
    """Stamp the chunks of one run with the same collection time and run id."""

    def __init__(self, str_url: str, *, cls_contract: FileContract) -> None:
        """Start a run.

        Parameters
        ----------
        str_url : str
            The ZIP's URL.
        cls_contract : FileContract
            The file's contract.
        """
        self._str_url = str_url
        self._cls_contract = cls_contract
        self._cls_run: pd.Series | None = None

    def stamp(self, df_chunk: pd.DataFrame, *, str_member: str) -> pd.DataFrame:
        """Stamp one chunk, reusing the first chunk's run values.

        Parameters
        ----------
        df_chunk : pandas.DataFrame
            A typed chunk.
        str_member : str
            The member it came from.

        Returns
        -------
        pandas.DataFrame
            The stamped chunk.
        """
        df_out, self._cls_run = _stamp_chunk(
            df_chunk,
            str_url=self._str_url,
            str_member=str_member,
            cls_run=self._cls_run,
            cls_contract=self._cls_contract,
        )
        return df_out


class _BaseRiskScenariosReader(IngestionReader):
    """Reader of one B3 risk-scenario file, by HTTP byte range.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to keep the downloaded ``FP`` zip used for factor names. Scenario
        bytes are never written to disk.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Retry schedule for the range requests and the ``FP`` download.
    on_fp_error : {"null", "raise"}, optional
        What :meth:`list_factors` does when the ``FP`` name lookup fails: ``"null"`` (default)
        leaves ``NAME`` null and records the reason in ``NAME_STATUS``; ``"raise"`` re-raises.
    """

    _SPEC: ClassVar[RiskScenariosSpec]

    def __init__(
        self,
        date_ref: date,
        *,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
        on_fp_error: str = "null",
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        date_ref : datetime.date
            Trading session; the URL is built for this date.
        path_raw : pathlib.Path, optional
            Directory in which to keep the downloaded ``FP`` zip used for factor names.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Retry schedule for the range requests and the ``FP`` download.
        on_fp_error : str
            ``"null"`` or ``"raise"``; see the class docstring.

        Raises
        ------
        ValueError
            If ``on_fp_error`` is not ``"null"`` or ``"raise"``.
        """
        if on_fp_error not in _ON_FP_ERROR:
            raise ValueError(f"on_fp_error must be one of {sorted(_ON_FP_ERROR)}")
        self.date_ref = date_ref
        self.path_raw = path_raw
        self.on_fp_error = on_fp_error
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def build_url(self) -> str:
        """Return the ZIP URL for :attr:`date_ref`.

        Returns
        -------
        str
            The archive URL for the session date.
        """
        return f"{self._SPEC.str_url_base}{self.date_ref:%y%m%d}.zip"

    def _members(self) -> dict[int, RemoteZipMember]:
        """Return the factor members of the day's ZIP keyed by factor id.

        Returns
        -------
        dict[int, RemoteZipMember]
            Factor members keyed by factor id.

        Raises
        ------
        ValueError
            If two members hold the same factor.
        """
        list_pairs = [
            (int_fpr, cls_member)
            for cls_member in list_members(
                self.build_url(), cls_retry_policy=self._cls_retry_policy
            )
            if (int_fpr := _fpr_id(cls_member.str_name)) is not None
        ]
        dict_members = dict(list_pairs)
        if len(dict_members) != len(list_pairs):
            raise ValueError(f"a factor has two members in {self.build_url()}")
        return dict_members

    def _pick(self, fpr_ids: Sequence[int] | None) -> list[RemoteZipMember]:
        """Return the members of ``fpr_ids`` (all when ``None``); unknown ids raise.

        Parameters
        ----------
        fpr_ids : sequence of int or None
            Factor ids to select; ``None`` selects every factor.

        Returns
        -------
        list of RemoteZipMember
            The selected members, in the order requested.

        Raises
        ------
        KeyError
            If an id is not in the day's file.
        """
        dict_members = self._members()
        if fpr_ids is None:
            return list(dict_members.values())
        self._require_factors(fpr_ids, dict_members=dict_members)
        return [dict_members[i] for i in fpr_ids]

    def _require_factors(
        self, fpr_ids: Sequence[int], *, dict_members: dict[int, RemoteZipMember]
    ) -> None:
        """Refuse factors the archive does not hold.

        Parameters
        ----------
        fpr_ids : sequence of int
            Factors asked for.
        dict_members : dict
            Factor to member.

        Raises
        ------
        KeyError
            Listing the missing ones.
        """
        list_missing = [i for i in fpr_ids if i not in dict_members]
        if list_missing:
            raise KeyError(f"factors not in {self.build_url()}: {list_missing}")

    def _fp_names(self) -> dict[int, str]:
        """Download the day's ``FP`` file (300 s timeout, retried) and map factor id to name.

        Returns
        -------
        dict[int, str]
            Factor name keyed by factor id.
        """
        cls_fp = PrimitiveRiskFactorsReader(self.date_ref)
        str_url = cls_fp.build_url()
        with raw_workspace(self.path_raw) as path_dir:
            path_zip = download_file(
                str_url,
                path_dest=path_dir / url_filename(str_url),
                int_timeout_s=_FP_TIMEOUT_S,
                cls_retry_policy=self._cls_retry_policy or _FP_RETRY_POLICY,
            )
            df_fp = read_table(
                cls_fp.locate_table(path_zip),
                str_sheet="",
                dict_dtypes=cls_fp.dict_dtypes,
                cls_contract=cls_fp.cls_contract,
                list_date_cols=cls_fp.list_date_cols,
                cls_layout=RawLayout(str_csv_sep=cls_fp.str_csv_sep),
            )
        return dict(zip(df_fp["ID_DO_FPR"].tolist(), df_fp["NOME_DO_FPR"].tolist(), strict=True))

    def list_factors(self) -> pd.DataFrame:
        """List the factors in the day's file with sizes and names.

        Returns
        -------
        pd.DataFrame
            ``ID_DO_FPR``, ``MEMBER``, ``COMPRESSED_BYTES``, ``UNCOMPRESSED_BYTES``, ``NAME`` (from
            the day's ``FP`` file; null when unavailable) and ``NAME_STATUS`` (``OK``,
            ``FP_TIMEOUT``, ``FP_HTTP_ERROR``, ``FP_PARSE_ERROR`` or ``NOT_IN_FP``).

        Raises
        ------
        Exception
            The name-lookup error itself, when ``on_fp_error="raise"``.
        """
        dict_members = self._members()
        dict_names, str_failure = self._lookup_names()
        return pd.DataFrame(
            {
                "ID_DO_FPR": pd.array(list(dict_members), dtype="Int64"),
                "MEMBER": pd.array([m.str_name for m in dict_members.values()], dtype="string"),
                "COMPRESSED_BYTES": pd.array(
                    [m.int_compressed_size for m in dict_members.values()], dtype="Int64"
                ),
                "UNCOMPRESSED_BYTES": pd.array(
                    [m.int_uncompressed_size for m in dict_members.values()], dtype="Int64"
                ),
                "NAME": pd.array([dict_names.get(i) for i in dict_members], dtype="string"),
                "NAME_STATUS": pd.array(
                    [
                        str_failure or ("OK" if i in dict_names else "NOT_IN_FP")
                        for i in dict_members
                    ],
                    dtype="string",
                ),
            }
        )

    def _lookup_names(self) -> tuple[dict[int, str], str | None]:
        """Look the factor names up, turning a failure into a status when allowed.

        With ``on_fp_error="raise"`` nothing is caught.

        Returns
        -------
        tuple
            Names by factor and the failure's ``NAME_STATUS`` code, or ``None``.
        """
        tuple_caught = () if self.on_fp_error == "raise" else _FP_LOOKUP_ERRORS
        try:
            return self._fp_names(), None
        except tuple_caught as cls_err:
            return {}, self._name_failure(cls_err)

    def _name_failure(self, cls_err: Exception) -> str:
        """Log a failed name lookup.

        It never raises: an error passed as an argument and raised again would be tied to the
        frames holding it in a cycle.

        Parameters
        ----------
        cls_err : Exception
            The failure.

        Returns
        -------
        str
            Its ``NAME_STATUS`` code.
        """
        self._cls_logger.log_message(f"FP name lookup failed: {cls_err}", str_level="warning")
        return _fp_status(cls_err)

    def _day0_rows(self, cls_member: RemoteZipMember) -> tuple[str, list[list[str]]]:
        """Read only the leading day-0 block of one member (stops at the first change).

        Parameters
        ----------
        cls_member : RemoteZipMember
            The factor member to read.

        Returns
        -------
        tuple of (str, list of list of str)
            The member's header date (ISO) and the day-0 rows of its first scenario.
        """
        iter_chunks = iter_member(
            self.build_url(), cls_member=cls_member, cls_retry_policy=self._cls_retry_policy
        )
        try:
            str_date, iter_rows = _open_rows(iter_chunks, cls_spec=self._SPEC)
            return str_date, _first_scenario_of_day0(iter_rows)
        finally:
            iter_chunks.close()

    def read_day0(self, fpr_ids: Sequence[int] | None = None) -> pd.DataFrame:
        """Read holding-period day 0 of the chosen factors.

        One range request of ~25 KB per factor, on 4 threads; the member is not read past the
        first scenario's day-0 block.

        Parameters
        ----------
        fpr_ids : sequence of int, optional
            Factors to read; ``None`` reads every factor in the file.

        Returns
        -------
        pd.DataFrame
            Typed rows (the decimal-comma columns as exact ``Decimal``), provenance-stamped.

        Raises
        ------
        KeyError
            If an id is not in the day's file.
        """
        list_members_ = self._pick(fpr_ids)
        with ThreadPoolExecutor(max_workers=_WORKERS) as cls_pool:
            list_results = list(cls_pool.map(self._day0_rows, list_members_))
        list_rows = [r for _, rows in list_results for r in rows]
        str_hash = hashlib.sha256("\n".join(";".join(r) for r in list_rows).encode()).hexdigest()
        str_date = list_results[0][0] if list_results else self.date_ref.isoformat()
        return stamp_provenance(
            _typed_frame(list_rows, str_date=str_date, cls_spec=self._SPEC),
            str_url=self.build_url(),
            cls_contract=self._SPEC.cls_contract,
            str_content_hash=str_hash,
            str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
        )

    def read(self) -> pd.DataFrame:
        """Read day 0 of every factor in the file (see :meth:`read_day0`).

        Returns
        -------
        pd.DataFrame
            Day 0 of all factors.
        """
        return self.read_day0(None)

    def iter_scenarios(
        self,
        fpr_ids: Sequence[int],
        *,
        days: Sequence[int] | None = None,
        rows_per_chunk: int = 250_000,
    ) -> Iterator[pd.DataFrame]:
        """Stream the **full** scenarios of the chosen factors, in bounded chunks.

        Members are streamed block by block and never held whole.
        Rows come in file order (scenario, then day), so filtering by ``days`` saves memory, not
        download. Chunks are typed, contract-checked and stamped with ``url``, ``member`` (the ZIP
        member) and ``updated_at`` (collection time), plus the usual ``source_key``,
        ``package_version`` and ``ingestion_run_id`` shared by the whole call; ``content_hash`` is
        null, since a member's hash is unknown until its stream ends.

        Parameters
        ----------
        fpr_ids : sequence of int
            Factors to read; required, so no call downloads every member by accident.
        days : sequence of int, optional
            Holding-period days to keep (``0`` to ``10``); ``None`` keeps all.
        rows_per_chunk : int, optional
            Rows per yielded frame (default 250,000).

        Yields
        ------
        pd.DataFrame
            Typed rows, at most ``rows_per_chunk`` each.

        Raises
        ------
        KeyError
            If an id is not in the day's file.
        """
        set_days = None if days is None else {str(d) for d in days}
        cls_stamper = _RunStamper(self.build_url(), cls_contract=self._SPEC.cls_contract)
        for cls_member in self._pick(fpr_ids):
            yield from self._member_chunks(
                cls_member,
                set_days=set_days,
                int_rows=min(max(rows_per_chunk, 1), sys.maxsize),
                cls_stamper=cls_stamper,
            )

    def _member_chunks(
        self,
        cls_member: RemoteZipMember,
        *,
        set_days: set[str] | None,
        int_rows: int,
        cls_stamper: _RunStamper,
    ) -> Iterator[pd.DataFrame]:
        """Stream one member as typed, stamped chunks, closing its download at the end.

        The rows of a chunk are dropped before the next one is read, so only one is held.

        Parameters
        ----------
        cls_member : RemoteZipMember
            The member.
        set_days : set of str or None
            Days to keep; ``None`` keeps all.
        int_rows : int
            Rows per chunk.
        cls_stamper : _RunStamper
            Stamps every chunk of one run alike.

        Yields
        ------
        pandas.DataFrame
            One chunk.
        """
        iter_chunks = iter_member(
            self.build_url(), cls_member=cls_member, cls_retry_policy=self._cls_retry_policy
        )
        try:
            str_date, iter_rows = _open_rows(iter_chunks, cls_spec=self._SPEC)
            iter_kept = (
                iter_rows
                if set_days is None
                else (row for row in iter_rows if row[_IDX_DAY] in set_days)
            )
            for list_rows in iter(lambda: list(itertools.islice(iter_kept, int_rows)), []):
                yield cls_stamper.stamp(
                    _typed_frame(list_rows, str_date=str_date, cls_spec=self._SPEC),
                    str_member=cls_member.str_name,
                )
                del list_rows
        finally:
            iter_chunks.close()
