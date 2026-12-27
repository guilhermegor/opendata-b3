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
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_listed_cash_dividends import (
    B3_LISTED_CASH_DIVIDENDS,
)
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import FileContract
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

    Raises
    ------
    ValueError
        If ``trading_names`` is empty or holds a blank name (the source then answers 0 records).

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_route : str
        ``GetListedCashDividends``.
    cls_contract : FileContract
        The columns a consumer may rely on.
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
        if isinstance(trading_names, str):
            raise ValueError("trading_names must be a list of names, not a single string")
        if not trading_names or any(not name.strip() for name in trading_names):
            raise ValueError("trading_names must hold at least one non-blank trading name")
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
        from opendata_b3._internal.utils.http_downloader import downloader_for

        fn_download = downloader_for(self._cls_retry_policy)
        with self._workspace() as path_dir:
            list_rows: list[dict[str, object]] = []
            list_pages: list[Path] = []
            str_url = ""
            for int_idx, str_name in enumerate(self.trading_names):
                int_repeat = self.trading_names[:int_idx].count(str_name)
                list_name_rows, list_name_pages, str_name_url = self._read_pages(
                    fn_download,
                    path_dir=path_dir,
                    dict_extra={"tradingName": str_name},
                    # quoted: B3 names hold spaces and slashes, invalid in a file name.
                    # A name listed twice is fetched twice, so its second file gets "+1".
                    str_tag=f"{self.str_source_key}_{quote(str_name, safe='')}"
                    + (f"+{int_repeat}" if int_repeat else ""),
                )
                self._check_fields(list_name_rows)
                list_rows.extend({**row, "tradingName": str_name} for row in list_name_rows)
                list_pages.extend(list_name_pages)
                str_url = str_url or str_name_url
            df_raw = pd.DataFrame(
                {
                    "TRADING_NAME": [row["tradingName"] for row in list_rows],
                    **{col: [row.get(key) for row in list_rows] for key, col in _COLUMNS.items()},
                },
                dtype=object,
            )
            for col in _DATE_COLS:
                df_raw[col] = df_raw[col].map(br_date_text)
            for col in _DECIMAL_COLS:
                df_raw[col] = df_raw[col].map(_br_decimal_text)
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
