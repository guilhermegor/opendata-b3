"""Warranties - international securities accepted as collateral by the B3 clearing house.

Reads the worksheet ``Títulos Internacionais`` of the workbook linked from B3's page *Garantias
aceitas* (the same ZIP as the sovereign bonds reader)::

    www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/
    administracao-de-riscos/garantias/garantias-aceitas/

**Layout source.** No B3 layout document was found: the layout inferred from the file downloaded
on 2026-12-26 (379 rows) is the contract. Column names are B3's header labels in ``UPPER_SNAKE``.

**Not only bonds.** The list also holds ADRs and US stocks, which have no maturity and no coupon.
``CODIGO_TITULO`` is **not** a key (289 distinct values on that date), and some maturities and
next coupons are already past. ``CUSIP`` and ``ISIN`` are text, leading zeros kept. A date cell
that carries a time of day is cut to the date. Rows are never dropped.

**A current snapshot, not a series.** Neither the page nor the sheet carries a reference date.

Usage::

    from opendata_b3.warranties import WarrantiesInternationalSecuritiesReader

    df = WarrantiesInternationalSecuritiesReader().read()
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.warranties.warranties_international_securities import (  # noqa: E501
    WARRANTIES_INTERNATIONAL_SECURITIES,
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


_PAGE_URL: str = (
    "https://www.b3.com.br/pt_br/produtos-e-servicos/compensacao-e-liquidacao/clearing/"
    "administracao-de-riscos/garantias/garantias-aceitas/"
)
_SHEET: str = "Títulos Internacionais"
_LINK_TEXT: str = "Títulos Nacionais"
_SOURCE_COLUMNS: tuple[str, ...] = WARRANTIES_INTERNATIONAL_SECURITIES.tuple_required
_COLUMNS: tuple[str, ...] = (
    "IDENTIFICADOR_DO_INSTRUMENTO",
    "TIPO_TITULO_INTERNACIONAL",
    "CODIGO_TITULO",
    "ISIN",
    "CUSIP",
    "DATA_DE_VENCIMENTO",
    "PROXIMO_PAGAMENTO_DE_COUPON",
)
_DATE_COLUMNS: tuple[str, ...] = ("DATA_DE_VENCIMENTO", "PROXIMO_PAGAMENTO_DE_COUPON")


@type_checker
def normalize_sheet(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Clean and type the sheet as read: rename, strip whitespace, cut dates to the day.

    Parameters
    ----------
    df_raw : pd.DataFrame
        The sheet as read, all text, with B3's own header labels.

    Returns
    -------
    pd.DataFrame
        The typed frame (both dates as ``date``, missing where the cell is blank, the rest
        text), before provenance.

    Raises
    ------
    ContractError
        If the sheet has no row, a blank identifier or ISIN, or a date cell that is not a date.
    """
    df_sheet = clean_sheet(df_raw, tuple_source=_SOURCE_COLUMNS, tuple_columns=_COLUMNS)
    require_filled(df_sheet, tuple_columns=("IDENTIFICADOR_DO_INSTRUMENTO", "ISIN"))
    for str_col, str_label in zip(_DATE_COLUMNS, _SOURCE_COLUMNS[-2:], strict=True):
        # A whitespace-only cell is empty after the strip, and means no date.
        df_sheet[str_col] = (
            df_sheet[str_col]
            .replace("", pd.NA)
            .map(lambda v, label=str_label: parse_date(v, str_label=label), na_action="ignore")
        )
    return apply_dtypes(
        df_sheet,
        dict_dtypes=dict.fromkeys([c for c in df_sheet.columns if c not in _DATE_COLUMNS], "str"),
        list_date_cols=list(_DATE_COLUMNS),
    )


class WarrantiesInternationalSecuritiesReader(BaseWarrantiesReader):
    """Reader for the international securities B3 accepts as clearing collateral.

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
        """Download the current collateral workbook and return its international securities.

        Returns
        -------
        pd.DataFrame
            One row per list entry, provenance appended.

        Raises
        ------
        ContractError
            If the page has no workbook link or more than one, the ZIP does not hold exactly one
            ``.xlsx``, or the sheet violates the contract.
        """
        with raw_workspace(self.path_raw) as path_dir:
            str_zip_url, path_zip, list_xlsx = self._download_workbooks(
                _PAGE_URL,
                fn_find=lambda str_html: find_zip_url(
                    str_html, str_page_url=_PAGE_URL, str_link_text=_LINK_TEXT
                ),
                path_dir=path_dir,
                str_source_key=WARRANTIES_INTERNATIONAL_SECURITIES.str_source_key,
            )
            if len(list_xlsx) != 1:
                raise ContractError([f"expected one .xlsx in {path_zip.name}, found {list_xlsx}"])
            df_raw = read_table(
                list_xlsx[0],
                str_sheet=resolve_sheet_name(list_xlsx[0], tuple_known_names=(_SHEET,)),
                dict_dtypes=dict.fromkeys(_SOURCE_COLUMNS, "str"),
                cls_contract=WARRANTIES_INTERNATIONAL_SECURITIES,
            )
            df_typed = normalize_sheet(df_raw)
            str_key = WARRANTIES_INTERNATIONAL_SECURITIES.str_source_key
            self._cls_logger.log_message(f"{str_key}: {len(df_typed)} rows read", str_level="info")
            return stamp_provenance(
                df_typed,
                str_url=str_zip_url,
                cls_contract=WARRANTIES_INTERNATIONAL_SECURITIES,
                str_content_hash=hash_artifact(path_zip),
                str_package_version=resolve_package_version(DISTRIBUTION_NAME),
            )
