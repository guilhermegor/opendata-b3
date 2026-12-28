"""B3 cash dividends of listed companies (``listedCompaniesProxy`` ``GetListedCashDividends``).

Takes the B3 trading names (``TRADING_NAME`` of :class:`B3ListedCompaniesReader`) and returns their
cash proceeds; the response has no issuer, so ``TRADING_NAME`` is appended. A name without
proceeds contributes no rows. Money and ratios are exact ``Decimal``.

Usage::

    from opendata_b3.market_data import B3ListedCashDividendsReader

    df = B3ListedCashDividendsReader(trading_names=["PETROBRAS"]).read()
"""

from __future__ import annotations

from collections.abc import Sequence
from operator import methodcaller
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_listed_cash_dividends import (
    B3_LISTED_CASH_DIVIDENDS,
)
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes, convert_columns
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.market_data._base_listed_companies_reader import (
    _BaseListedCompaniesReader,
    br_date_text,
)
from opendata_b3.market_data._base_theoretical_portfolio_reader import _br_decimal_text


_COLUMNS: dict[str, str] = {
    "typeStock": "TYPE_STOCK",
    "dateApproval": "DATE_APPROVAL",
    "valueCash": "VALUE_CASH",
    "ratio": "RATIO",
    "corporateAction": "CORPORATE_ACTION",
    "lastDatePriorEx": "LAST_DATE_PRIOR_EX",
    "dateClosingPricePriorExDate": "DATE_CLOSING_PRICE_PRIOR_EX_DATE",
    "closingPricePriorExDate": "CLOSING_PRICE_PRIOR_EX_DATE",
    "quotedPerShares": "QUOTED_PER_SHARES",
    "corporateActionPrice": "CORPORATE_ACTION_PRICE",
    "lastDateTimePriorEx": "LAST_DATE_TIME_PRIOR_EX",
}
_DATE_COLS: tuple[str, ...] = (
    "DATE_APPROVAL",
    "LAST_DATE_PRIOR_EX",
    "DATE_CLOSING_PRICE_PRIOR_EX_DATE",
)
_DECIMAL_COLS: tuple[str, ...] = (
    "VALUE_CASH",
    "RATIO",
    "CLOSING_PRICE_PRIOR_EX_DATE",
    "QUOTED_PER_SHARES",
    "CORPORATE_ACTION_PRICE",
)
_TEXT_COLS: tuple[str, ...] = ("TRADING_NAME", "TYPE_STOCK", "CORPORATE_ACTION")


@type_checker
def _require_name_list(trading_names: Sequence[str]) -> None:
    """Refuse one name passed as a string.

    Parameters
    ----------
    trading_names : sequence of str
        What the caller passed.

    Raises
    ------
    ValueError
        If it is a string.
    """
    if isinstance(trading_names, str):
        raise ValueError("trading_names must be a list of names, not a single string")


@type_checker
def _require_non_blank(trading_names: Sequence[str]) -> None:
    """Refuse no names, or a blank one.

    Parameters
    ----------
    trading_names : sequence of str
        What the caller passed.

    Raises
    ------
    ValueError
        If empty or holding a blank.
    """
    if not trading_names or any(not name.strip() for name in trading_names):
        raise ValueError("trading_names must hold at least one non-blank trading name")


class B3ListedCashDividendsReader(_BaseListedCompaniesReader):
    """Reader for the cash proceeds of the given trading names.

    Parameters
    ----------
    trading_names : sequence of str
        B3 trading names, e.g. ``["PETROBRAS"]``.
    path_raw : pathlib.Path, optional
        Directory in which to keep each raw JSON page.
    cls_logger : LogEmitter, optional
        Injected log sink.
    cls_retry_policy : RetryPolicy, optional
        Injected retry schedule.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_route : str
        ``GetListedCashDividends``.
    cls_contract : FileContract
        The columns a consumer may rely on.

    Raises
    ------
    ValueError
        If ``trading_names`` is empty or holds a blank name (the source then answers 0 records).
    """

    str_source_key = "b3_listed_cash_dividends"
    str_route = "GetListedCashDividends"
    cls_contract: FileContract = B3_LISTED_CASH_DIVIDENDS
    set_fields = frozenset(_COLUMNS)

    def __init__(
        self,
        trading_names: Sequence[str],
        *,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        trading_names : sequence of str
            B3 trading names, e.g. ``["PETROBRAS"]``.
        path_raw : pathlib.Path, optional
            Directory in which to keep each raw JSON page.
        cls_logger : LogEmitter, optional
            Injected log sink.
        cls_retry_policy : RetryPolicy, optional
            Injected retry schedule.

        Raises
        ------
        ValueError
            If ``trading_names`` is a bare string, empty, or holds a blank name.
        """
        _require_name_list(trading_names)
        _require_non_blank(trading_names)
        super().__init__(path_raw, cls_logger=cls_logger, cls_retry_policy=cls_retry_policy)
        self.trading_names = list(trading_names)

    def read(self) -> pd.DataFrame:
        """Fetch every page of every trading name and return one typed, stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per proceed, provenance columns appended; empty (typed) when none exist.

        Raises
        ------
        ValueError
            If the source refuses the page size, a page is empty, the totals disagree or a row
            carries an unknown field.
        """
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        with self._workspace() as path_dir:
            list_rows, list_pages, str_url = self._read_names(fn_download, path_dir=path_dir)
            df_raw = pd.DataFrame(
                {
                    "TRADING_NAME": [row["tradingName"] for row in list_rows],
                    **{col: [row.get(key) for row in list_rows] for key, col in _COLUMNS.items()},
                },
                dtype=object,
            )
            convert_columns(
                df_raw, list_cols=list(_DATE_COLS), fn_convert=methodcaller("map", br_date_text)
            )
            convert_columns(
                df_raw,
                list_cols=list(_DECIMAL_COLS),
                fn_convert=methodcaller("map", _br_decimal_text),
            )
            return self._finish(
                df_raw,
                str_first_url=str_url,
                list_pages=list_pages,
                fn_type=lambda df: apply_dtypes(
                    df,
                    dict_dtypes={col: "str" for col in _TEXT_COLS},
                    list_date_cols=_DATE_COLS,
                    list_datetime_cols=["LAST_DATE_TIME_PRIOR_EX"],
                    list_decimal_cols=_DECIMAL_COLS,
                ),
            )

    def _read_names(
        self, fn_download: http_downloader.DownloadFn, *, path_dir: Path
    ) -> tuple[list[dict[str, object]], list[Path], str]:
        """Read every requested name's pages.

        Parameters
        ----------
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where pages are written.

        Returns
        -------
        tuple
            Rows tagged with their trading name, page files and the first URL.
        """
        list_rows: list[dict[str, object]] = []
        list_pages: list[Path] = []
        str_url = ""
        for int_idx, str_name in enumerate(self.trading_names):
            list_name_rows, list_name_pages, str_name_url = self._read_pages(
                fn_download,
                path_dir=path_dir,
                dict_extra={"tradingName": str_name},
                str_tag=self._file_tag(int_idx),
            )
            self._check_fields(list_name_rows)
            list_rows.extend({**row, "tradingName": str_name} for row in list_name_rows)
            list_pages.extend(list_name_pages)
            str_url = str_url or str_name_url
        return list_rows, list_pages, str_url

    def _file_tag(self, int_idx: int) -> str:
        """Return the file name prefix of one requested name.

        The name is quoted, as B3 names hold spaces and slashes, invalid in a file name. A name
        listed twice is fetched twice, so its second file gets ``+1``.

        Parameters
        ----------
        int_idx : int
            Position in the request.

        Returns
        -------
        str
            The prefix.
        """
        str_name = self.trading_names[int_idx]
        int_repeat = self.trading_names[:int_idx].count(str_name)
        str_suffix = f"+{int_repeat}" if int_repeat else ""
        return f"{self.str_source_key}_{quote(str_name, safe='')}{str_suffix}"
