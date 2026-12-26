"""Data contract — B3 cash dividends of a listed company (``CompanyCall/GetListedCashDividends``).

The response carries no issuer, so the reader appends ``TRADING_NAME`` (the request argument).
Columns are the source's JSON keys in upper-snake.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


B3_LISTED_CASH_DIVIDENDS = FileContract(
    "B3 Listed Cash Dividends",
    "b3_listed_cash_dividends",
    (
        "TRADING_NAME",
        "TYPE_STOCK",
        "DATE_APPROVAL",
        "VALUE_CASH",
        "RATIO",
        "CORPORATE_ACTION",
        "LAST_DATE_PRIOR_EX",
        "DATE_CLOSING_PRICE_PRIOR_EX_DATE",
        "CLOSING_PRICE_PRIOR_EX_DATE",
        "QUOTED_PER_SHARES",
        "CORPORATE_ACTION_PRICE",
        "LAST_DATE_TIME_PRIOR_EX",
    ),
    (),
)
