"""Warranties - Brazilian sovereign bonds accepted as collateral by the B3 clearing house.

Reads the worksheet ``Títulos Públicos Federais`` of the workbook that B3's page *Garantias
aceitas* publishes::

    www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/
    administracao-de-riscos/garantias/garantias-aceitas/

The page is static HTML served to a plain HTTP client — no headless browser is needed. Its link
*Títulos Nacionais e Títulos soberanos Internacionais para depósito em garantia* points at a ZIP
holding one ``.xlsx``; the reader finds that link by its text (not by an XPath, which the old
stpstone module hard-coded and which breaks when the page gains a block), downloads the ZIP and
reads the sheet. The workbook's other sheet, the international securities, belongs to a sibling
reader.

**Layout source.** B3 publishes no layout document for the workbook, so the layout **inferred from
the live payload** (2026-12-10, 223 rows) is the contract: ``ID``, ``Ativo``, ``ISIN``,
``Sub Tipo``, ``Identificador da Garantia`` and ``Vencimento``. Columns are those header labels in
``UPPER_SNAKE``: ``ID``, ``ATIVO``, ``ISIN``, ``SUB_TIPO``, ``IDENTIFICADOR_DA_GARANTIA`` and
``VENCIMENTO`` (``date``). Every column but ``VENCIMENTO`` is text: ``ID`` and
``IDENTIFICADOR_DA_GARANTIA`` are identifiers, not quantities, and nothing in the sheet is a
decimal amount.

**A current snapshot, not a series.** The list is whatever B3 accepts *today*: neither the page
nor the workbook carries a reference date, so there is no ``date_ref`` and no history. The
provenance ``updated_at`` is when it was fetched, ``url`` is the ZIP's address and ``content_hash``
fingerprints the ZIP, so a stored frame can tell one snapshot from another.

**What is cleaned, and what is not.** The sheet is hand-maintained: some ``ID`` cells carry a
leading tab and line break, some ``Sub Tipo`` cells are right-padded with spaces (``NTN-F``,
``NTN-F     ``) and ``Vencimento`` mixes real Excel dates with ``dd/mm/yyyy`` text. The reader
strips the whitespace and parses both date forms. It never drops or merges a row: the list is
**not unique** on ``ID`` or on ``ISIN`` (the same bond appears more than once, with different
spellings of ``Ativo`` or different ``Identificador da Garantia``), and each of those rows is
B3's own entry.

Usage::

    from opendata_b3.warranties import WarrantiesBrSovereignBondsReader

    df = WarrantiesBrSovereignBondsReader().read()
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import re
from urllib.parse import unquote, urljoin

import pandas as pd

from opendata_b3._internal.config.contracts.warranties.warranties_br_sovereign_bonds import (
    WARRANTIES_BR_SOVEREIGN_BONDS,
)
from opendata_b3._internal.config.ports.ingestion_reader import IngestionReader
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    read_table,
    resolve_sheet_name,
)
from opendata_b3._internal.utils.text import normalize_text
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import extract_all


WARRANTIES_PAGE_URL: str = (
    "https://www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/"
    "administracao-de-riscos/garantias/garantias-aceitas/"
)
_DISTRIBUTION_NAME: str = "opendata-b3"
_SOURCE_KEY: str = "warranties_br_sovereign_bonds"
_SHEET: str = "Títulos Públicos Federais"
# The page link's text; the same ZIP serves the national and the international bonds.
_LINK_TEXT: str = "Títulos Nacionais"
_SOURCE_COLUMNS: tuple[str, ...] = WARRANTIES_BR_SOVEREIGN_BONDS.tuple_required
_COLUMNS: tuple[str, ...] = (
    "ID",
    "ATIVO",
    "ISIN",
    "SUB_TIPO",
    "IDENTIFICADOR_DA_GARANTIA",
    "VENCIMENTO",
)
_COLUMN_RENAMES: dict[str, str] = dict(zip(_SOURCE_COLUMNS, _COLUMNS, strict=True))
_DAY_FIRST = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
_ANCHOR = re.compile(r'<a\b[^>]*?\bhref="([^"]*)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")


@type_checker
def find_workbook_zip_url(str_html: str, str_page_url: str) -> str:
    """Return the absolute URL of the collateral workbook's ZIP on the *Garantias aceitas* page.

    The link is picked by its text (``Títulos Nacionais e Títulos soberanos Internacionais…``)
    and a ``.zip`` target, and resolved against the page URL: B3 writes it as
    ``../../../../../../../data/files/…``.

    Parameters
    ----------
    str_html : str
        The page source.
    str_page_url : str
        The URL the page was fetched from, which the relative ``href`` is resolved against.

    Returns
    -------
    str
        The absolute ZIP URL.

    Raises
    ------
    ContractError
        If the page has no such link, or has more than one with different targets.
    """
    set_urls = {
        urljoin(str_page_url, str_href)
        for str_href, str_inner in _ANCHOR.findall(str_html)
        if _LINK_TEXT in " ".join(_TAG.sub(" ", str_inner).split())
        and unquote(str_href).lower().endswith(".zip")
    }
    if len(set_urls) != 1:
        raise ContractError(
            [f"expected one '{_LINK_TEXT}' .zip link on the page, found {sorted(set_urls)}"]
        )
    return next(iter(set_urls))


@type_checker
def _parse_expiry(str_value: str) -> str:
    """Return a ``Vencimento`` cell as ISO ``YYYY-MM-DD``.

    The sheet holds real Excel dates (read as ``2027-01-01 00:00:00``) and ``dd/mm/yyyy`` text
    side by side, so each cell is parsed by its own shape rather than by a column-wide format.

    Parameters
    ----------
    str_value : str
        The cell text.

    Returns
    -------
    str
        The date, ISO formatted.

    Raises
    ------
    ContractError
        If the cell is neither shape.
    """
    str_clean = str_value.strip()
    cls_match = _DAY_FIRST.fullmatch(str_clean)
    try:
        if cls_match is not None:
            return date(
                int(cls_match.group(3)), int(cls_match.group(2)), int(cls_match.group(1))
            ).isoformat()
        return datetime.fromisoformat(str_clean).date().isoformat()
    except ValueError as err:
        raise ContractError([f"Vencimento is neither dd/mm/yyyy nor ISO: {str_value!r}"]) from err


@type_checker
def normalize_sheet(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Clean and type the sheet as read: rename, strip whitespace, parse ``Vencimento``.

    Parameters
    ----------
    df_raw : pd.DataFrame
        The sheet as read, all text, with B3's own header labels.

    Returns
    -------
    pd.DataFrame
        The typed frame (``VENCIMENTO`` as ``date``, the rest text), before provenance.

    Raises
    ------
    ContractError
        If the sheet has no row, a blank ``ID``, ``ISIN`` or ``Vencimento``, or a
        ``Vencimento`` that is not a date.
    """
    list_unnamed = [
        col
        for col in df_raw.columns
        if str(col).startswith("Unnamed:") and df_raw[col].isna().all()
    ]
    df_sheet = df_raw.drop(columns=list_unnamed)
    # A column B3 adds flows through as text, per the contracts convention.
    dict_extra = {
        col: normalize_text(str(col)).upper().replace(" ", "_")
        for col in df_sheet.columns
        if col not in _SOURCE_COLUMNS
    }
    df_sheet = df_sheet[[*_SOURCE_COLUMNS, *dict_extra]].rename(
        columns={**_COLUMN_RENAMES, **dict_extra}
    )
    for str_col in df_sheet.columns:
        df_sheet[str_col] = df_sheet[str_col].str.strip()
    if df_sheet.empty:
        raise ContractError(["the sheet has a header and no row"])
    for str_col in ("ID", "ISIN"):
        if (df_sheet[str_col].fillna("") == "").any():
            raise ContractError([f"{str_col} is blank on at least one row"])
    if df_sheet["VENCIMENTO"].isna().any():
        raise ContractError(["Vencimento is blank on at least one row"])
    df_sheet["VENCIMENTO"] = df_sheet["VENCIMENTO"].map(_parse_expiry)
    return apply_dtypes(
        df_sheet,
        dict_dtypes=dict.fromkeys([*_COLUMNS[:-1], *dict_extra.values()], "str"),
        list_date_cols=["VENCIMENTO"],
    )


class WarrantiesBrSovereignBondsReader(IngestionReader):
    """Reader for the Brazilian sovereign bonds B3 accepts as clearing collateral.

    Parameters
    ----------
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded page and ZIP (bronze layer).
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the downloads.
    """

    def __init__(
        self,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        path_raw : pathlib.Path, optional
            Directory in which to keep the downloaded page and ZIP (bronze layer).
        cls_logger : LogEmitter, optional
            Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
        cls_retry_policy : RetryPolicy, optional
            Injected retry/backoff schedule for the downloads.
        """
        self.path_raw = path_raw
        self._cls_logger = cls_logger if cls_logger is not None else LogEmitter()
        self._cls_retry_policy = cls_retry_policy

    def read(self) -> pd.DataFrame:
        """Download the current collateral workbook and return its sovereign bonds.

        Returns
        -------
        pd.DataFrame
            One row per list entry: ``ID``, ``ATIVO``, ``ISIN``, ``SUB_TIPO``,
            ``IDENTIFICADOR_DA_GARANTIA`` and ``VENCIMENTO``, provenance appended.

        Raises
        ------
        ContractError
            If the page has no workbook link, the ZIP does not hold exactly one ``.xlsx``, or the
            sheet violates the contract.
        """
        from opendata_b3._internal.utils.http_downloader import downloader_for, url_filename

        fn_download = downloader_for(self._cls_retry_policy)
        with raw_workspace(self.path_raw) as path_dir:
            path_page = fn_download(WARRANTIES_PAGE_URL, path_dir / "page.html")
            str_zip_url = find_workbook_zip_url(
                path_page.read_text(encoding="utf-8"), WARRANTIES_PAGE_URL
            )
            path_zip = fn_download(str_zip_url, path_dir / url_filename(unquote(str_zip_url)))
            list_xlsx = [
                path
                for path in extract_all(path_zip, path_dir / "workbook")
                if path.suffix.lower() == ".xlsx"
            ]
            if len(list_xlsx) != 1:
                raise ContractError([f"expected one .xlsx in {path_zip.name}, found {list_xlsx}"])
            df_raw = read_table(
                list_xlsx[0],
                resolve_sheet_name(list_xlsx[0], (_SHEET,)),
                dict.fromkeys(_SOURCE_COLUMNS, "str"),
                WARRANTIES_BR_SOVEREIGN_BONDS,
            )
            df_typed = normalize_sheet(df_raw)
            self._cls_logger.log_message(f"{_SOURCE_KEY}: {len(df_typed)} rows read", "info")
            return stamp_provenance(
                df_typed,
                str_zip_url,
                WARRANTIES_BR_SOVEREIGN_BONDS,
                hash_artifact(path_zip),
                resolve_package_version(_DISTRIBUTION_NAME),
            )
