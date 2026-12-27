"""Shared lifecycle for every reader of B3's instruments file ``IN{yymmdd}.zip`` (BVBG.028.02).

One download, many datasets. B3 serves the whole trading session's instrument registry as a
single ISO-20022 XML: one ``<Instrm>`` record per instrument, whose type-specific fields nest
under exactly **one** of 20 ``<InstrmInf>`` sub-blocks (``EqtyInf`` for an equity, ``ADRInf``
for an ADR, ``OptnOnEqtsInf`` for an equity option, …). The consolidated reader flattens every
record with a ``*`` wildcard; a per-type reader keeps the records carrying its own sub-block and
maps that block's full field list.

That makes them the same read with different projections, so the lifecycle — build the URL,
download with retry, retain the raw artifact, extract the latest snapshot's XML, flatten through
:func:`~opendata_b3._internal.utils.xml_reader.read_xml`, validate, type, stamp provenance —
lives here **once**, and a concrete reader declares only what differs:

    class InstrumentsFileAdrReader(_BaseInstrumentsFileReader):
        str_source_key = "instruments_file_adr"
        cls_contract = INSTRUMENTS_FILE_ADR
        str_sub_block = "ADRInf"              # the row filter and the path prefix
        dict_own_paths = {"TCKR_SYMB": "TckrSymb", ...}

Like ``_base_pregao_reader``, this is a **section-local** base sitting beside the readers that
share it, and it implements the thin
:class:`~opendata_b3._internal.config.ports.ingestion_reader.IngestionReader` port like any other
adapter. It is a *separate* base from ``_base_pregao_reader`` because the payload is nested XML,
not a tabular member — the case that base's docstring defers to the port.

**Column naming.** Canonical column = ``pascal_to_upper_snake`` of the BVBG.028 tag abbreviation
(``TckrSymb`` → ``TCKR_SYMB``, ``CFICd`` → ``CFICD``), the library-wide convention shared with
``daily_bulletin``. Where a leaf tag is too generic to stand alone (``OthrId/Id``,
``OthrId/Tp/Prtry``, ``FinInstrmAttrCmon/Desc``), the name is qualified by its parent block
(``OTHR_ID``, ``OTHR_ID_TP``, ``INSTRM_DESC``) — a bare ``ID`` or ``DESC`` column would be
meaningless in a datalake, and ``DESC`` is a reserved word in most SQL engines.

**Memory scales with the rows kept, not the file size** (#167). ``read_xml`` streams the document
and releases each record once projected, so a per-type read no longer pays for the whole 660 MB
artifact: measured against a real ``IN260729``, a 2-row ``FICInf`` read peaks at ~1.13 GB against
the consolidated reader's ~1.86 GB, where both previously cost ~3.0–3.6 GB.

``_ROW_TAG``: Local name of the repeating instrument-record element, confirmed against a live IN
file: BVBG.028 wraps each instrument in <Instrm> (not the guessed <InstrmRcrd>).

``_RE_SNAPSHOT_STAMP``: B3 publishes the session's instruments file more than once a day, and
ships every snapshot in the same archive. Each one declares when it was generated in its
BizFileHdr, within the first kilobyte — so the snapshot can be dated without parsing the ~660 MB
body.

``_DECLARED_COUNT_PATH``: Beside the generation time, the same header block declares how many
records the snapshot carries (`<Instrm>` is a "message" in ISO-20022 terms). Verified equal to
the parsed count on both snapshots of IN260729: 183.174 and 183.164. It is what tells a truncated
download apart from a quiet session — the seam takes the path, never the tag name.

``_COMMON_PATHS``: The per-record blocks that sit *outside* InstrmInf and are therefore common to
every instrument type: report parameters, the instrument identification, and the common
attributes. All 13 were observed on all 183,164 records of a real IN file (issue #143's fixture),
which is why a per-type reader inherits them rather than each redeclaring its own identity
columns.

``_COMMON_DATE_COLS``: Date columns of the common block — declared here so a subclass never
restates them.

In every per-type reader, a leaf reached through a reference container (UndrlygInstrmId,
TrgtInstrmId, AsstSttlmInd, OptnExrcInstrmId) is qualified by that container, because those
references repeat the ISO-20022 identification shape of the record itself: a bare Tp/Prtry would
be one field wearing a different name in every reader of this one file.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
import re
from typing import Protocol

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
from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.typing import ProtocolTypeCheckerMeta, type_checker
from opendata_b3._internal.utils.xml_reader import XmlLayout, read_xml
from opendata_b3._internal.utils.zip_extractor import (
    extract_members,
    list_member_names,
    peek_member,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


_DISTRIBUTION_NAME: str = "opendata-b3"

_ROW_TAG: str = "Instrm"

_RE_SNAPSHOT_STAMP: re.Pattern[bytes] = re.compile(rb"<CreDtAndTm>([^<]+)</CreDtAndTm>")
_HEADER_PROBE_BYTES: int = 4096

_DECLARED_COUNT_PATH: str = "BizGrpDtls/TtlNbOfMsg"

_COMMON_PATHS: dict[str, str] = {
    "RPT_DT": "RptParams/RptDtAndTm/Dt",
    "ACTVTY_IND": "RptParams/ActvtyInd",
    "FRQCY": "RptParams/Frqcy",
    "NET_POS_ID": "RptParams/NetPosId",
    "UPD_TP": "RptParams/UpdTp",
    "OTHR_ID": "FinInstrmId/OthrId/Id",
    "OTHR_ID_TP": "FinInstrmId/OthrId/Tp/Prtry",
    "MKT_IDR_CD": "FinInstrmId/PlcOfListg/MktIdrCd",
    "ASST": "FinInstrmAttrCmon/Asst",
    "ASST_DESC": "FinInstrmAttrCmon/AsstDesc",
    "MKT_NM": "FinInstrmAttrCmon/Mkt",
    "SGMT_NM": "FinInstrmAttrCmon/Sgmt",
    "INSTRM_DESC": "FinInstrmAttrCmon/Desc",
}

_COMMON_DATE_COLS: tuple[str, ...] = ("RPT_DT",)

_REQUIRED_ATTRS: tuple[str, ...] = ("str_source_key", "cls_contract")


@type_checker
def _snapshot_stamp(path_zip: Path, *, str_member: str) -> str:
    """Return the ``CreDtAndTm`` a snapshot declares in its header, without extracting it.

    The stamp is ISO-8601 (``2026-07-29T18:39:48``), so it sorts correctly as text — no parsing
    needed to order two snapshots of the same session. Only the header is decompressed: a
    snapshot's body runs to hundreds of megabytes, and dating it must not cost a read of it.

    Parameters
    ----------
    path_zip : pathlib.Path
        The archive holding the snapshots.
    str_member : str
        The BVBG.028.02 XML member to date.

    Returns
    -------
    str
        The declared generation timestamp.

    Raises
    ------
    ValueError
        If the header does not declare one — without it there is no way to tell which snapshot
        is current, and picking the wrong one silently drops instruments.
    """
    match_stamp = _RE_SNAPSHOT_STAMP.search(
        peek_member(path_zip, str_member=str_member, int_bytes=_HEADER_PROBE_BYTES)
    )
    if match_stamp is None:
        raise ValueError(
            f"no <CreDtAndTm> in the first {_HEADER_PROBE_BYTES} bytes of {str_member}"
        )
    return match_stamp.group(1).decode()


class XmlFlattener(Protocol, metaclass=ProtocolTypeCheckerMeta):
    """The call shape of :attr:`_BaseInstrumentsFileReader.flatten_xml`."""

    def __call__(self, path_xml: Path, *, path_flat: Path) -> None:
        """Write the flattened copy of one XML.

        Parameters
        ----------
        path_xml : pathlib.Path
            The extracted XML.
        path_flat : pathlib.Path
            Where to write the flattened XML.
        """
        ...


@type_checker
def _require_attributes(cls_reader: type) -> None:
    """Refuse a concrete reader that does not set every required attribute.

    Parameters
    ----------
    cls_reader : type
        The subclass.

    Raises
    ------
    NotImplementedError
        Naming the missing attributes.
    """
    list_missing = [str_attr for str_attr in _REQUIRED_ATTRS if not hasattr(cls_reader, str_attr)]
    if list_missing:
        raise NotImplementedError(
            f"{cls_reader.__name__} must set class attribute(s): {', '.join(list_missing)}"
        )


@type_checker
def _members_ending(path_archive: Path, *, str_suffix: str) -> list[str]:
    """Return the archive's members with a suffix, ignoring case.

    Parameters
    ----------
    path_archive : pathlib.Path
        The ZIP.
    str_suffix : str
        Lower-case suffix.

    Returns
    -------
    list of str
        The names.
    """
    return [
        str_name
        for str_name in list_member_names(path_archive)
        if str_name.lower().endswith(str_suffix)
    ]


@type_checker
def _open_inner_zip(
    path_archive: Path, *, set_seen: set[str], path_dir: Path, str_source: str
) -> Path:
    """Extract the next inner ZIP not opened yet.

    Parameters
    ----------
    path_archive : pathlib.Path
        The ZIP holding no XML.
    set_seen : set of str
        Inner names already opened, updated in place.
    path_dir : pathlib.Path
        Where to extract.
    str_source : str
        The download's name, for the message.

    Returns
    -------
    pathlib.Path
        The inner ZIP.

    Raises
    ------
    ValueError
        If there is none left.
    """
    list_zip = [
        str_name
        for str_name in _members_ending(path_archive, str_suffix=".zip")
        if str_name not in set_seen
    ]
    if not list_zip:
        raise ValueError(f"no .xml member in {str_source}")
    set_seen.add(list_zip[0])
    return extract_members(path_archive, path_dest_dir=path_dir, list_members=[list_zip[0]])[0]


@type_checker
def _latest_xml(path_download: Path, *, path_dir: Path) -> Path:
    """Open nested ZIPs until one holds XML, then extract its newest snapshot.

    Parameters
    ----------
    path_download : pathlib.Path
        The downloaded ZIP.
    path_dir : pathlib.Path
        Where to extract.

    Returns
    -------
    pathlib.Path
        The XML file.
    """
    path_archive = path_download
    set_seen: set[str] = set()
    while not (list_xml := _members_ending(path_archive, str_suffix=".xml")):
        path_archive = _open_inner_zip(
            path_archive, set_seen=set_seen, path_dir=path_dir, str_source=path_download.name
        )
    str_latest = max(list_xml, key=lambda name: _snapshot_stamp(path_archive, str_member=name))
    return extract_members(path_archive, path_dest_dir=path_dir, list_members=[str_latest])[0]


class _BaseInstrumentsFileReader(IngestionReader):
    """Template-method base for a reader of the BVBG.028.02 instruments file.

    A subclass sets :attr:`str_source_key` and :attr:`cls_contract`, then declares its
    projection: either :attr:`str_sub_block` + :attr:`dict_own_paths` (a per-type reader) or
    :attr:`dict_paths` outright (the consolidated reader, which spans every type).

    ``str_sub_block``: How this reader projects the file. A per-type reader names its sub-block
    and that block's own fields; a reader spanning every type supplies whole paths and drops the
    common columns.

    ``str_row_tag``: Local name of the repeating record; another BVBG message (029 holds <Inds>)
    overrides it.

    Attributes
    ----------
    str_source_key : str
        Source key routed into provenance (must be set by the subclass).
    cls_contract : FileContract
        The contract the flattened frame must satisfy (must be set by the subclass).
    str_sub_block : str or None
        Local name of the ``InstrmInf`` sub-block this reader projects (``"ADRInf"``). When set,
        only records carrying that block become rows, and every path in :attr:`dict_own_paths`
        is resolved beneath it. ``None`` (default) reads every record.
    dict_own_paths : mapping of {str: str}
        Column → path **relative to the sub-block** (``"TckrSymb"``, ``"Ppsn/Ccy"``). Ignored
        when :attr:`str_sub_block` is ``None``.
    dict_common_paths : mapping of {str: str}
        The per-record blocks outside ``InstrmInf``, prepended to every reader's columns.
        Defaults to :data:`_COMMON_PATHS`; the consolidated reader overrides it to ``{}``
        because its column set is pinned to B3's published UP2DATA layout by the drift oracle.
    list_date_cols : sequence of str
        Sub-block columns coerced to ``datetime.date`` (the common block's are added for you).
    list_decimal_cols : sequence of str
        Columns coerced to exact :class:`decimal.Decimal` — money, quantities and multipliers,
        never a binary float.
    flatten_xml : callable or None
        ``(path_xml, *, path_flat)``; when set, the file it writes is read in place of the
        extracted XML.
    """

    str_source_key: str
    cls_contract: FileContract

    str_sub_block: str | None = None
    dict_own_paths: Mapping[str, str] = {}  # noqa: RUF012 - immutable by convention, never mutated
    dict_common_paths: Mapping[str, str] = _COMMON_PATHS
    dict_full_paths: Mapping[str, tuple[str, ...]] | None = None
    dict_joins: Mapping[str, tuple[str, str, str]] = {}  # noqa: RUF012 - never mutated
    str_row_tag: str = _ROW_TAG
    flatten_xml: XmlFlattener | None = None

    list_date_cols: Sequence[str] = ()
    list_decimal_cols: Sequence[str] = ()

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
        if not cls.__dict__.get("bool_abstract_base", False):
            _require_attributes(cls)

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
            Trading session to read; the URL is built for this date.
        path_raw : pathlib.Path, optional
            Directory in which to **keep** the downloaded raw ``.zip`` (the datalake's bronze
            layer). ``None`` (default) uses a temporary directory removed on exit.
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule for the download; ``None`` uses the seam's default.
        """
        self.date_ref = date_ref
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def build_url(self) -> str:
        """Return the ``IN{yymmdd}.zip`` download URL for :attr:`date_ref`.

        Returns
        -------
        str
            The Pesquisa por Pregão download URL for the session's instruments file.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=IN{self.date_ref:%y%m%d}.zip"

    @property
    def dict_paths(self) -> dict[str, tuple[str, ...]]:
        """The full column → alternative-paths map this reader flattens with.

        Composed from the common per-record blocks plus this reader's own sub-block fields,
        each prefixed with ``InstrmInf/<sub_block>/``. A reader that spans every type (the
        consolidated one) sets :attr:`dict_full_paths` instead and supplies whole paths.

        Returns
        -------
        dict of {str: tuple of str}
            Column → the ordered alternative record-relative paths, as ``read_xml`` expects.
        """
        dict_out: dict[str, tuple[str, ...]] = {
            str_col: (str_path,) for str_col, str_path in self.dict_common_paths.items()
        }
        if self.dict_full_paths is not None:
            return {**dict_out, **self.dict_full_paths}
        return {**dict_out, **self._sub_block_paths()}

    def _sub_block_paths(self) -> dict[str, tuple[str, ...]]:
        """Return the reader's own paths below its sub-block.

        Returns
        -------
        dict of {str: tuple of str}
            Column to path; empty without a sub-block.
        """
        if self.str_sub_block is None:
            return {}
        str_prefix = f"InstrmInf/{self.str_sub_block}"
        return {
            str_col: (f"{str_prefix}/{str_path}",)
            for str_col, str_path in self.dict_own_paths.items()
        }

    @property
    def dict_dtypes(self) -> dict[str, str]:
        """The dtype map: text for every column that is not a date or a decimal.

        Every column the source sends must be typed explicitly — never pandas' inference — so
        this is derived from :attr:`dict_paths` rather than restated per reader. Non-date,
        non-decimal columns stay source text, keeping the source's exact bytes for fidelity.

        Returns
        -------
        dict of {str: str}
            Column → dtype string for :func:`~opendata_b3._internal.utils.dtypes.apply_dtypes`.
        """
        set_typed = {*self.list_all_date_cols, *self.list_decimal_cols}
        return {
            str_col: "str"
            for str_col in (*self.dict_paths, *self.dict_joins)
            if str_col not in set_typed
        }

    @property
    def list_all_date_cols(self) -> tuple[str, ...]:
        """The reader's date columns, including the common block's.

        Returns
        -------
        tuple of str
            Every column coerced to ``datetime.date``.
        """
        list_common = [
            str_col for str_col in _COMMON_DATE_COLS if str_col in self.dict_common_paths
        ]
        return (*list_common, *self.list_date_cols)

    def _locate_xml(self, path_download: Path, *, path_dir: Path) -> Path:
        """Extract the ZIP and return the XML member of the session's **latest** snapshot.

        The download is a ZIP **inside** a ZIP, and the inner archive carries one XML per
        intraday snapshot the exchange published for the session — a pre-open one and a
        post-close one on every file checked. The snapshots are cumulative: on ``IN260729``
        the later one held all 183,164 instruments of the earlier plus 10 more, and removed
        none. So the session's definitive picture is the snapshot with the greatest
        ``CreDtAndTm``, and reading any other silently drops the day's late registrations.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded ``IN{yymmdd}.zip``.
        path_dir : pathlib.Path
            The workspace directory to extract into.

        Returns
        -------
        pathlib.Path
            The extracted XML file of the latest snapshot — the **only** member written to disk —
            or what :attr:`flatten_xml` made of it.

        Raises
        ------
        ValueError
            If the archive holds no ``.xml`` member at all, or if a snapshot does not declare
            its ``CreDtAndTm`` (fail loudly rather than guess which snapshot is current).

        Notes
        -----
        The snapshots are dated from their headers *inside* the archive, so only the winner is
        ever extracted: writing every snapshot out would cost hundreds of megabytes of disk per
        read to then parse one of them.
        """
        path_xml = _latest_xml(path_download, path_dir=path_dir)
        return self._flattened(path_xml, path_dir=path_dir)

    def _flattened(self, path_xml: Path, *, path_dir: Path) -> Path:
        """Rewrite the XML when the reader declares a flattening step.

        Parameters
        ----------
        path_xml : pathlib.Path
            The extracted XML.
        path_dir : pathlib.Path
            Where to write.

        Returns
        -------
        pathlib.Path
            The file to read.
        """
        if self.flatten_xml is None:
            return path_xml
        path_flat = path_dir / f"{path_xml.stem}.flat.xml"
        self.flatten_xml(path_xml, path_flat=path_flat)
        return path_flat

    def read(self) -> pd.DataFrame:
        """Fetch, flatten, and provenance-stamp this reader's projection of the file.

        Returns
        -------
        pd.DataFrame
            The typed, contract-validated, provenance-stamped rows.

        Raises
        ------
        ContractError
            When the flattened frame violates :attr:`cls_contract`.
        ValueError
            When the archive holds no XML member; when a snapshot inside it does not declare its
            ``CreDtAndTm``; or when the chosen snapshot's declared record count is absent,
            non-numeric, or different from the number of records parsed (an incomplete download).
        """
        str_url = self.build_url()
        with raw_workspace(self.path_raw) as path_dir:
            path_download = http_downloader.downloader_for(self._cls_retry_policy)(
                str_url, path_dest=path_dir / http_downloader.url_filename(str_url)
            )
            self._cls_logger.log_message(
                f"downloaded {self.str_source_key} from {str_url}", str_level="info"
            )
            path_xml = self._locate_xml(path_download, path_dir=path_dir)
            df_typed = read_xml(
                path_xml,
                cls_layout=XmlLayout(
                    str_row_tag=self.str_row_tag,
                    dict_paths=self.dict_paths,
                    str_row_filter=None
                    if self.str_sub_block is None
                    else f"InstrmInf/{self.str_sub_block}",
                    dict_joins=self.dict_joins,
                    str_declared_count_path=_DECLARED_COUNT_PATH,
                ),
                dict_dtypes=self.dict_dtypes,
                cls_contract=self.cls_contract,
                list_date_cols=self.list_all_date_cols,
                list_decimal_cols=self.list_decimal_cols,
            )
            return stamp_provenance(
                df_typed,
                str_url=str_url,
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifact(path_download),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )
