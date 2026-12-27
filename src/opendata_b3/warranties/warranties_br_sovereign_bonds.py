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

``_LINK_TEXT``: The page link's text; the same ZIP serves the national and the international
bonds.
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.warranties.warranties_br_sovereign_bonds import (
    WARRANTIES_BR_SOVEREIGN_BONDS,
)
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    read_table,
    resolve_sheet_name,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.warranties._base_warranties_reader import (
    DISTRIBUTION_NAME,
    BaseWarrantiesReader,
    clean_sheet,
    find_zip_url,
    parse_date,
    require_filled,
)


WARRANTIES_PAGE_URL: str = (
    "https://www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/"
    "administracao-de-riscos/garantias/garantias-aceitas/"
)
_SOURCE_KEY: str = "warranties_br_sovereign_bonds"
_SHEET: str = "Títulos Públicos Federais"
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


@type_checker
def find_workbook_zip_url(str_html: str, *, str_page_url: str) -> str:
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
    return find_zip_url(str_html, str_page_url=str_page_url, str_link_text=_LINK_TEXT)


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
    df_sheet = clean_sheet(df_raw, tuple_source=_SOURCE_COLUMNS, tuple_columns=_COLUMNS)
    require_filled(df_sheet, tuple_columns=("ID", "ISIN"))
    if df_sheet["VENCIMENTO"].isna().any():
        raise ContractError(["Vencimento is blank on at least one row"])
    df_sheet["VENCIMENTO"] = df_sheet["VENCIMENTO"].map(
        lambda v: parse_date(v, str_label="Vencimento")
    )
    return apply_dtypes(
        df_sheet,
        dict_dtypes=dict.fromkeys([c for c in df_sheet.columns if c != "VENCIMENTO"], "str"),
        list_date_cols=["VENCIMENTO"],
    )


class WarrantiesBrSovereignBondsReader(BaseWarrantiesReader):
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
        with raw_workspace(self.path_raw) as path_dir:
            str_zip_url, path_zip, list_xlsx = self._download_workbooks(
                WARRANTIES_PAGE_URL,
                fn_find=lambda str_html: find_workbook_zip_url(
                    str_html, str_page_url=WARRANTIES_PAGE_URL
                ),
                path_dir=path_dir,
                str_source_key=WARRANTIES_BR_SOVEREIGN_BONDS.str_source_key,
            )
            if len(list_xlsx) != 1:
                raise ContractError([f"expected one .xlsx in {path_zip.name}, found {list_xlsx}"])
            df_raw = read_table(
                list_xlsx[0],
                str_sheet=resolve_sheet_name(list_xlsx[0], tuple_known_names=(_SHEET,)),
                dict_dtypes=dict.fromkeys(_SOURCE_COLUMNS, "str"),
                cls_contract=WARRANTIES_BR_SOVEREIGN_BONDS,
            )
            df_typed = normalize_sheet(df_raw)
            self._cls_logger.log_message(
                f"{_SOURCE_KEY}: {len(df_typed)} rows read", str_level="info"
            )
            return stamp_provenance(
                df_typed,
                str_url=str_zip_url,
                cls_contract=WARRANTIES_BR_SOVEREIGN_BONDS,
                str_content_hash=hash_artifact(path_zip),
                str_package_version=resolve_package_version(DISTRIBUTION_NAME),
            )
