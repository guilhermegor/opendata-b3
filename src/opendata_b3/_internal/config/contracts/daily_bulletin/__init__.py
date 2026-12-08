"""Data contracts for the daily_bulletin (BDI) section.

Mirrors ``src/opendata_b3/daily_bulletin/`` one-for-one: a reader
``daily_bulletin/<dataset>.py`` has its contract at
``config/contracts/daily_bulletin/<dataset>.py``. The section folder already names the
macro-section, so the filename drops the redundant ``bdi_`` prefix (``stocks_summary.py``,
not ``bdi_stocks_summary.py``).

Convention: **one contract per file**, each defining a single ``FileContract`` instance; this
aggregator re-exports them so the parent ``contracts`` package (and callers) import from one
place.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.btb_lending_open_positions import (
    BDI_BTB_LENDING_OPEN_POSITIONS,
)
from opendata_b3._internal.config.contracts.daily_bulletin.btb_loan_balance import (
    BDI_BTB_LOAN_BALANCE,
)
from opendata_b3._internal.config.contracts.daily_bulletin.consolidated_records import (
    BDI_CONSOLIDATED_RECORDS,
)
from opendata_b3._internal.config.contracts.daily_bulletin.debentures_business import (
    BDI_DEBENTURES_BUSINESS,
)
from opendata_b3._internal.config.contracts.daily_bulletin.di_over import BDI_DI_OVER
from opendata_b3._internal.config.contracts.daily_bulletin.economic_indicators import (
    BDI_ECONOMIC_INDICATORS,
)
from opendata_b3._internal.config.contracts.daily_bulletin.historical_exchange import (
    BDI_HISTORICAL_EXCHANGE,
)
from opendata_b3._internal.config.contracts.daily_bulletin.instrument_registration import (
    BDI_INSTRUMENT_REGISTRATION,
)
from opendata_b3._internal.config.contracts.daily_bulletin.open_positions_equities import (
    BDI_OPEN_POSITIONS_EQUITIES,
)
from opendata_b3._internal.config.contracts.daily_bulletin.repodebenture import (
    BDI_REPODEBENTURE,
)
from opendata_b3._internal.config.contracts.daily_bulletin.repurchase_dealings import (
    BDI_REPURCHASE_DEALINGS,
)
from opendata_b3._internal.config.contracts.daily_bulletin.sale_off import BDI_SALE_OFF
from opendata_b3._internal.config.contracts.daily_bulletin.stock import BDI_STOCK
from opendata_b3._internal.config.contracts.daily_bulletin.stocks_summary import (
    BDI_STOCKS_SUMMARY,
)
from opendata_b3._internal.config.contracts.daily_bulletin.tda import BDI_TDA
from opendata_b3._internal.config.contracts.daily_bulletin.trade import BDI_TRADE


__all__ = [
    "BDI_BTB_LENDING_OPEN_POSITIONS",
    "BDI_BTB_LOAN_BALANCE",
    "BDI_CONSOLIDATED_RECORDS",
    "BDI_ECONOMIC_INDICATORS",
    "BDI_DI_OVER",
    "BDI_HISTORICAL_EXCHANGE",
    "BDI_DEBENTURES_BUSINESS",
    "BDI_OPEN_POSITIONS_EQUITIES",
    "BDI_SALE_OFF",
    "BDI_TDA",
    "BDI_TRADE",
    "BDI_STOCK",
    "BDI_INSTRUMENT_REGISTRATION",
    "BDI_REPODEBENTURE",
    "BDI_REPURCHASE_DEALINGS",
    "BDI_STOCKS_SUMMARY",
]
