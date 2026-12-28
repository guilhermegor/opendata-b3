"""Warranties - acceptance limits of the variable-income and debenture collateral of B3.

Reads the workbooks behind the link *planilha de limites do mês atual e do mês anterior* of B3's
page *Limites de renda variável e fixa*::

    www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/
    administracao-de-riscos/garantias/limites-de-renda-variavel-e-fixa/

**Scope is wider than the name.** The three sheets hold stocks, units, ETFs, BDRs and FIIs, ADRs
(with US stocks) and debentures; ``PLANILHA`` says which sheet a row came from.

**Every month in the ZIP is returned** (two on 2026-12-26). ``MES_REFERENCIA`` (the first
day of the month, taken from the workbook's file name, as no sheet carries a date) tells them
apart: filter it before adding.

**What the limit is.** A quantity of the security, not money. B3's *Manual de Administração de
Risco da Câmara B3* (version of 2026-02-23), section 6.3.4, applies it to each participant,
identified by CNPJ, CPF or CVM code, together with participants of the same financial
conglomerate or acting jointly, whatever the purpose of the collateral.

**Layout source.** No B3 layout document was found: the layout inferred from the file downloaded
on 2026-12-26 is the contract.

Usage::

    from opendata_b3.warranties import WarrantiesStocksUnitsEtfsReader

    df = WarrantiesStocksUnitsEtfsReader().read()
    df = df[df["MES_REFERENCIA"] == df["MES_REFERENCIA"].max()]
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re

import pandas as pd

from opendata_b3._internal.config.contracts.warranties.warranties_stocks_units_etfs import (
    WARRANTIES_STOCKS_UNITS_ETFS,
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
    list_workbook_sheets,
    read_table,
)
from opendata_b3._internal.utils.text import normalize_text
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import list_member_names
from opendata_b3.warranties._base_warranties_reader import (
    DISTRIBUTION_NAME,
    BaseWarrantiesReader,
    clean_sheet,
    find_zip_url,
    require_filled,
)


_PAGE_URL: str = (
    "https://www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/"
    "administracao-de-riscos/garantias/limites-de-renda-variavel-e-fixa/"
)
_LINK_TEXT: str = "planilha de limites"
_OTHER_SPREADSHEETS = {".xls", ".xlsm", ".xlsb", ".ods"}
_SHEETS: tuple[str, ...] = ("Ações, BDRs, ETFs, FIIs e Units", "ADR", "DEB")
_SOURCE_COLUMNS: tuple[str, ...] = WARRANTIES_STOCKS_UNITS_ETFS.tuple_required
_COLUMNS: tuple[str, ...] = ("CODIGO", "ISIN", "LIMITE_QUANTIDADE")
_MONTHS: tuple[str, ...] = (
    "janeiro",
    "fevereiro",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
_FILE_NAME = re.compile(r".+_([^_]+)_(\d{4})\.xlsx")


@type_checker
def parse_reference_month(str_file_name: str) -> date:
    """Return the month a limits workbook refers to, from its ``…_<Mês>_<AAAA>.xlsx`` name.

    Parameters
    ----------
    str_file_name : str
        The workbook's file name.

    Returns
    -------
    datetime.date
        The first day of that month.

    Raises
    ------
    ContractError
        If the name has another shape.
    """
    cls_match = _FILE_NAME.fullmatch(str_file_name)
    str_month = normalize_text(cls_match.group(1)) if cls_match else ""
    if cls_match is None or str_month not in _MONTHS:
        raise ContractError([f"no reference month in the file name {str_file_name!r}"])
    return date(int(cls_match.group(2)), _MONTHS.index(str_month) + 1, 1)


@type_checker
def normalize_sheet(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Clean and type one sheet as read: rename, strip whitespace, make the limit an integer.

    Parameters
    ----------
    df_raw : pd.DataFrame
        The sheet as read, all text, with B3's own header labels.

    Returns
    -------
    pd.DataFrame
        ``CODIGO`` and ``ISIN`` as text, ``LIMITE_QUANTIDADE`` as ``int64``.

    Raises
    ------
    ContractError
        If the sheet has no row, a blank code or ISIN, or a limit that is not a whole number.
    """
    df_sheet = clean_sheet(
        df_raw,
        tuple_source=_SOURCE_COLUMNS,
        tuple_columns=_COLUMNS,
        tuple_reserved=("PLANILHA", "MES_REFERENCIA"),
    )
    require_filled(df_sheet, tuple_columns=("CODIGO", "ISIN"))
    series_bad = ~df_sheet["LIMITE_QUANTIDADE"].fillna("").str.fullmatch(r"\d+")
    if series_bad.any():
        list_bad = df_sheet.loc[series_bad, "LIMITE_QUANTIDADE"].tolist()[:5]
        raise ContractError([f"Limite (quantidade) is not a whole number: {list_bad}"])
    return apply_dtypes(
        df_sheet,
        dict_dtypes={
            **dict.fromkeys([c for c in df_sheet.columns if c != "LIMITE_QUANTIDADE"], "str"),
            "LIMITE_QUANTIDADE": "int64",
        },
    )


@type_checker
def _require_sheets(path_xlsx: Path) -> None:
    """Refuse a workbook that lacks a sheet or has an unknown one.

    An unknown sheet would be a class of asset silently left out, so it fails too.

    Parameters
    ----------
    path_xlsx : pathlib.Path
        The workbook.

    Raises
    ------
    ContractError
        If the sheet names are not exactly the known ones.
    """
    set_sheets = set(list_workbook_sheets(path_xlsx))
    if set_sheets != set(_SHEETS):
        raise ContractError(
            [f"{path_xlsx.name}: expected sheets {list(_SHEETS)}, found {sorted(set_sheets)}"]
        )


@type_checker
def _read_sheet(path_xlsx: Path, *, str_sheet: str, dt_month: date) -> pd.DataFrame:
    """Read one sheet and label its rows.

    Parameters
    ----------
    path_xlsx : pathlib.Path
        The workbook.
    str_sheet : str
        The sheet.
    dt_month : datetime.date
        Reference month.

    Returns
    -------
    pandas.DataFrame
        The rows with ``PLANILHA`` and ``MES_REFERENCIA``.
    """
    df_raw = read_table(
        path_xlsx,
        str_sheet=str_sheet,
        dict_dtypes=dict.fromkeys(_SOURCE_COLUMNS, "str"),
        cls_contract=WARRANTIES_STOCKS_UNITS_ETFS,
    )
    df_sheet = normalize_sheet(df_raw)
    df_sheet["PLANILHA"] = pd.Series(str_sheet, index=df_sheet.index, dtype="string")
    df_sheet["MES_REFERENCIA"] = dt_month
    return df_sheet


@type_checker
def read_workbook(path_xlsx: Path, *, dt_month: date) -> pd.DataFrame:
    """Read the three sheets of one month's workbook.

    Parameters
    ----------
    path_xlsx : pathlib.Path
        The workbook.
    dt_month : datetime.date
        Its reference month.

    Returns
    -------
    pd.DataFrame
        The rows of the three sheets, with ``PLANILHA`` and ``MES_REFERENCIA``.

    Raises
    ------
    ContractError
        If a sheet is missing or unknown, or violates the contract.
    """
    _require_sheets(path_xlsx)
    return pd.concat(
        [_read_sheet(path_xlsx, str_sheet=sheet, dt_month=dt_month) for sheet in _SHEETS],
        ignore_index=True,
    )


@type_checker
def _require_only_xlsx(path_zip: Path) -> None:
    """Refuse a ZIP with a spreadsheet in another format: its month would be left out in silence.

    Parameters
    ----------
    path_zip : pathlib.Path
        The archive.

    Raises
    ------
    ContractError
        Listing them.
    """
    list_other = sorted(
        name
        for name in list_member_names(path_zip)
        if Path(name).suffix.lower() in _OTHER_SPREADSHEETS
    )
    if list_other:
        raise ContractError([f"spreadsheets that are not .xlsx in {path_zip.name}: {list_other}"])


@type_checker
def _require_workbooks(list_xlsx: list[Path], *, path_zip: Path) -> None:
    """Refuse a ZIP without any workbook.

    Parameters
    ----------
    list_xlsx : list of pathlib.Path
        The workbooks found.
    path_zip : pathlib.Path
        The archive.

    Raises
    ------
    ContractError
        If there is none.
    """
    if not list_xlsx:
        raise ContractError([f"no .xlsx in {path_zip.name}"])


@type_checker
def _reference_months(list_xlsx: list[Path]) -> list[date]:
    """Return the month of each workbook, refusing a repeated one.

    Parameters
    ----------
    list_xlsx : list of pathlib.Path
        The workbooks.

    Returns
    -------
    list of datetime.date
        One month per workbook.

    Raises
    ------
    ContractError
        If two workbooks name the same month.
    """
    list_months = [parse_reference_month(path.name) for path in list_xlsx]
    if len(set(list_months)) != len(list_months):
        raise ContractError([f"a reference month repeats: {[path.name for path in list_xlsx]}"])
    return list_months


class WarrantiesStocksUnitsEtfsReader(BaseWarrantiesReader):
    """Reader for the acceptance limits of B3's variable-income and debenture collateral.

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
        """Download the current limits and return every sheet of every month published.

        Returns
        -------
        pd.DataFrame
            One row per security, sheet and month, provenance appended.

        Raises
        ------
        ContractError
            If the page has no limits link or more than one, the ZIP holds no ``.xlsx`` or a
            spreadsheet in another format, a file name carries no month or repeats one, or a sheet
            violates the contract.
        """
        with raw_workspace(self.path_raw) as path_dir:
            str_zip_url, path_zip, list_xlsx = self._download_workbooks(
                _PAGE_URL,
                fn_find=lambda str_html: find_zip_url(
                    str_html, str_page_url=_PAGE_URL, str_link_text=_LINK_TEXT
                ),
                path_dir=path_dir,
                str_source_key=WARRANTIES_STOCKS_UNITS_ETFS.str_source_key,
            )
            _require_only_xlsx(path_zip)
            _require_workbooks(list_xlsx, path_zip=path_zip)
            list_months = _reference_months(list_xlsx)
            df_typed = pd.concat(
                [
                    read_workbook(path, dt_month=dt_month)
                    for dt_month, path in sorted(zip(list_months, list_xlsx, strict=True))
                ],
                ignore_index=True,
            )
            str_key = WARRANTIES_STOCKS_UNITS_ETFS.str_source_key
            self._cls_logger.log_message(f"{str_key}: {len(df_typed)} rows read", str_level="info")
            return stamp_provenance(
                df_typed,
                str_url=str_zip_url,
                cls_contract=WARRANTIES_STOCKS_UNITS_ETFS,
                str_content_hash=hash_artifact(path_zip),
                str_package_version=resolve_package_version(DISTRIBUTION_NAME),
            )
