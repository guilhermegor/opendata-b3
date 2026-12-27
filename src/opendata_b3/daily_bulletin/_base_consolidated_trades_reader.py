"""Shared lifecycle for the ``arquivos.b3.com.br`` consolidated-trades downloads.

``TradeInformationConsolidatedFile`` (regular session) and
``TradeInformationConsolidatedAfterHoursFile`` (after-market) are served by the same two-step
API and share the same CSV envelope, so one base reads both and a concrete reader names only its
file, contract and dtypes.

The download is a token hand-off, not a direct link:

1. ``GET api/download/requestname?fileName=<name>&date=<YYYY-MM-DD>&recaptchaToken=`` answers a
   small JSON whose ``redirectUrl`` / ``token`` carries a one-shot download token;
2. ``GET api/download/?token=<token>`` serves the file.

The payload is a plain CSV (not zipped): ``;`` between fields, ``,`` as the decimal mark, ISO
dates. **Line 1 is not the header** — it is a status line (``Status do Arquivo: Final``) naming
whether the publication is final. The base validates that the line is there, keeps its value in
:attr:`_BaseConsolidatedTradesReader.str_file_status` and logs anything other than ``Final``,
because a preliminary file read as final is a silently wrong session.

:meth:`_BaseConsolidatedTradesReader.locate_table` rewrites the CSV for ``read_table``: it drops
the status line, renames the header to ``UPPER_SNAKE_CASE`` and turns the decimal comma into a
point **as text** in the decimal columns, so the exact value never passes through a binary float.

Like the other section bases it is **library**-style: :meth:`read` returns a frame and persists
nothing, logging is an injected :class:`LogEmitter` and the retry schedule an injected
:class:`RetryPolicy`.
"""

from __future__ import annotations

from collections.abc import Sequence
import csv
from datetime import date
import io
import json
from pathlib import Path
from urllib.parse import quote, urlencode

import pandas as pd

from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import FileContract, RawLayout, read_table
from opendata_b3._internal.utils.text import pascal_to_upper_snake


ARQUIVOS_DOWNLOAD_BASE: str = "https://arquivos.b3.com.br/api/download"

# Distribution name (hyphenated) for importlib.metadata — NOT the import package name.
_DISTRIBUTION_NAME: str = "opendata-b3"
_STATUS_PREFIX: str = "Status do Arquivo:"
_STATUS_FINAL: str = "Final"
_TOKEN_KEY: str = "token"  # noqa: S105 - a JSON field name, not a credential
_REQUIRED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "str_file_name",
    "cls_contract",
    "dict_dtypes",
)


class _BaseConsolidatedTradesReader(IngestionReader):
    """Template-method base for the consolidated-trades CSV downloads.

    Attributes
    ----------
    str_source_key : str
        Source key routed into provenance (set by the subclass).
    str_file_name : str
        ``fileName`` the request endpoint expects, without date or extension (set by the
        subclass).
    cls_contract : FileContract
        The contract the CSV must satisfy (set by the subclass).
    dict_dtypes : dict of {str: str}
        ``UPPER_SNAKE_CASE`` column to dtype mapping enforced via ``apply_dtypes`` (set by the
        subclass).
    list_date_cols : sequence of str or None
        Columns coerced to ``datetime.date``.
    list_decimal_cols : sequence of str or None
        Columns coerced to exact :class:`decimal.Decimal`; their decimal comma is rewritten to
        a point before the read.
    str_file_status : str or None
        Value of the status line of the last :meth:`read` (``"Final"``), ``None`` before it.
    """

    str_source_key: str
    str_file_name: str
    cls_contract: FileContract
    dict_dtypes: dict[str, str]

    list_date_cols: Sequence[str] | None = None
    list_decimal_cols: Sequence[str] | None = None
    str_csv_sep: str = ";"
    str_file_status: str | None = None

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail loudly at subclass creation if a required class attribute is missing.

        Parameters
        ----------
        **kwargs : object
            Forwarded to :meth:`object.__init_subclass__`.

        Raises
        ------
        NotImplementedError
            If the subclass does not set every attribute in :data:`_REQUIRED_ATTRS`.
        """
        super().__init_subclass__(**kwargs)
        list_missing = [str_attr for str_attr in _REQUIRED_ATTRS if not hasattr(cls, str_attr)]
        if list_missing:
            raise NotImplementedError(
                f"{cls.__name__} must set class attribute(s): {', '.join(list_missing)}"
            )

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
            Trading session to read. **Required, with no default**: the endpoint is
            date-addressed, and guessing "the last business day" would silently read another
            session whenever the guess is wrong.
        path_raw : pathlib.Path, optional
            Directory in which to **keep** the raw artifacts (the request JSON and the CSV, the
            datalake's bronze layer). ``None`` (default) uses a temporary directory.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule for both downloads; ``None`` uses the seam default.
        """
        self.date_ref = date_ref
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def build_request_url(self) -> str:
        """Return the URL that trades the file name and date for a download token.

        Returns
        -------
        str
            ``…/requestname?fileName=<name>&date=<YYYY-MM-DD>&recaptchaToken=``.
        """
        str_query = urlencode(
            {
                "fileName": self.str_file_name,
                "date": f"{self.date_ref:%Y-%m-%d}",
                "recaptchaToken": "",
            }
        )
        return f"{ARQUIVOS_DOWNLOAD_BASE}/requestname?{str_query}"

    @staticmethod
    def build_download_url(str_token: str) -> str:
        """Return the URL that serves the file for a token.

        Parameters
        ----------
        str_token : str
            The token the request endpoint answered.

        Returns
        -------
        str
            ``…/api/download/?token=<token>``, the token percent-encoded because it is base64
            and may carry ``+``, ``/`` or ``=``.
        """
        return f"{ARQUIVOS_DOWNLOAD_BASE}/?token={quote(str_token, safe='')}"

    @staticmethod
    def parse_token(path_request: Path) -> str:
        """Extract the download token from the request endpoint's JSON answer.

        Parameters
        ----------
        path_request : pathlib.Path
            The downloaded JSON.

        Returns
        -------
        str
            The token — the ``token`` field, else the one in ``redirectUrl``.

        Raises
        ------
        ValueError
            If the answer carries no token (no file published for that date).
        """
        dict_answer = json.loads(path_request.read_text(encoding="utf-8"))
        str_redirect = str(dict_answer.get("redirectUrl") or "")
        str_token = str(
            dict_answer.get(_TOKEN_KEY) or str_redirect.partition(f"{_TOKEN_KEY}=")[2] or ""
        )
        if not str_token:
            raise ValueError(f"no download token in the request answer: {dict_answer!r}")
        return str_token

    def locate_table(self, path_download: Path) -> Path:
        """Turn the downloaded CSV into the headered, point-decimal CSV ``read_table`` reads.

        Parameters
        ----------
        path_download : pathlib.Path
            The CSV as served, status line first.

        Returns
        -------
        pathlib.Path
            A sibling ``.csv`` holding the renamed header and the normalised rows.

        Raises
        ------
        ValueError
            If the first line is not the status line, or a row's field count differs from the
            header's.
        """
        str_text = path_download.read_text(encoding="utf-8-sig")
        str_status_line, _, str_body = str_text.partition("\n")
        self.str_file_status = self._read_status(str_status_line.strip())
        self._warn_if_not_final()
        path_csv = path_download.with_name(f"{path_download.stem}_table.csv")
        path_csv.write_text(self._normalise(str_body), encoding="utf-8")
        return path_csv

    def _read_status(self, str_status_line: str) -> str:
        """Return the file's status from its first line.

        Parameters
        ----------
        str_status_line : str
            The stripped first line.

        Returns
        -------
        str
            The status.

        Raises
        ------
        ValueError
            If it is not a status line.
        """
        if not str_status_line.startswith(_STATUS_PREFIX):
            raise ValueError(
                f"{self.str_file_name}: first line is not a '{_STATUS_PREFIX}' line: "
                f"{str_status_line!r}"
            )
        return str_status_line.removeprefix(_STATUS_PREFIX).strip()

    def _warn_if_not_final(self) -> None:
        """Log a warning for a file that is not final."""
        if self.str_file_status != _STATUS_FINAL:
            self._cls_logger.log_message(
                f"{self.str_file_name} {self.date_ref:%Y-%m-%d} status is "
                f"{self.str_file_status!r}, not {_STATUS_FINAL!r}",
                str_level="warning",
            )

    def _normalise(self, str_body: str) -> str:
        """Rename the header and rewrite the decimal comma as a point in the decimal columns.

        Parameters
        ----------
        str_body : str
            The CSV with the status line already removed.

        Returns
        -------
        str
            The normalised CSV text.

        Raises
        ------
        ValueError
            If there is no header line, or a row's field count differs from the header's.
        """
        sep = self.str_csv_sep
        list_rows = [s.removesuffix("\r") for s in str_body.split("\n") if s.strip()]
        self._require_header(list_rows)
        list_header = [pascal_to_upper_snake(s) for s in list_rows[0].split(sep)]
        set_decimal_idx = {
            i for i, s in enumerate(list_header) if s in (self.list_decimal_cols or ())
        }
        buf_out = io.StringIO()
        cls_writer = csv.writer(buf_out, delimiter=sep, lineterminator="\n")
        cls_writer.writerow(list_header)
        cls_writer.writerows(
            self._fix_row(
                str_row,
                int_line=int_line,
                int_width=len(list_header),
                set_decimal_idx=set_decimal_idx,
            )
            for int_line, str_row in enumerate(list_rows[1:], start=3)
        )
        return buf_out.getvalue()

    def _require_header(self, list_rows: list[str]) -> None:
        """Refuse a body with no header line.

        Parameters
        ----------
        list_rows : list of str
            The non-blank lines.

        Raises
        ------
        ValueError
            If there is none.
        """
        if not list_rows:
            raise ValueError(f"{self.str_file_name}: no header after the status line")

    def _fix_row(
        self, str_row: str, *, int_line: int, int_width: int, set_decimal_idx: set[int]
    ) -> list[str]:
        """Split one row and write its decimal commas as points.

        Parameters
        ----------
        str_row : str
            The line.
        int_line : int
            Its line number in the file.
        int_width : int
            Number of header fields.
        set_decimal_idx : set of int
            Positions of the decimal columns.

        Returns
        -------
        list of str
            The fields.

        Raises
        ------
        ValueError
            If the row has another width.
        """
        list_fields = str_row.split(self.str_csv_sep)
        if len(list_fields) != int_width:
            raise ValueError(
                f"{self.str_file_name} line {int_line}: expected {int_width} "
                f"fields, got {len(list_fields)}"
            )
        return [
            s.replace(",", ".") if i in set_decimal_idx else s for i, s in enumerate(list_fields)
        ]

    def read(self) -> pd.DataFrame:
        """Request, download, read and provenance-stamp the file into a typed DataFrame.

        Returns
        -------
        pd.DataFrame
            The typed, contract-validated, provenance-stamped rows.
        """
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        str_request_url = self.build_request_url()
        with raw_workspace(self.path_raw) as path_dir:
            path_request = fn_download(
                str_request_url,
                path_dest=path_dir
                / f"{self.str_source_key}_{self.date_ref:%Y-%m-%d}_request.json",
            )
            str_url = self.build_download_url(self.parse_token(path_request))
            path_download = fn_download(
                str_url, path_dest=path_dir / f"{self.str_file_name}_{self.date_ref:%Y%m%d}.csv"
            )
            self._cls_logger.log_message(
                f"downloaded {self.str_source_key} for {self.date_ref:%Y-%m-%d}", str_level="info"
            )
            df_typed = read_table(
                self.locate_table(path_download),
                str_sheet="",
                dict_dtypes=self.dict_dtypes,
                cls_contract=self.cls_contract,
                list_date_cols=self.list_date_cols,
                list_decimal_cols=self.list_decimal_cols,
                cls_layout=RawLayout(str_csv_sep=self.str_csv_sep),
            )
            return stamp_provenance(
                df_typed,
                str_url=str_request_url,
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifact(path_download),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )
