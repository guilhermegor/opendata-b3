"""Data contracts for the project's input files (config layer).

A contract is **declarative configuration** of an input's expected shape — which columns a
source must carry, which must hold valid CNPJs — *not* data access, so contracts live in
``config`` beside the other declarative config (``inputs.yaml``, ``connection_db``), imported
by the model loaders and the controller boundary.

Convention: contracts are grouped into **section subpackages that mirror
``src/opendata_b3/`` one-for-one** (``daily_bulletin/stocks_summary.py`` beside the reader
``daily_bulletin/stocks_summary.py``), each file defining a single ``FileContract`` instance;
the section aggregators re-export upward so callers still import from one place:
``from opendata_b3._internal.config.contracts import BDI_STOCKS_SUMMARY, find_file_problems``.

A contract names only the columns a consumer **depends on**, not every column the source sends:
B3 adding a column must not break a read, while a removed one must fail loudly. Extra source
columns still flow through to the frame (and must be typed in the reader's ``dict_dtypes``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin import (
    BDI_BTB_LENDING_OPEN_POSITIONS,
    BDI_BTB_LOAN_BALANCE,
    BDI_CONSOLIDATED_RECORDS,
    BDI_DI_OVER,
    BDI_ECONOMIC_INDICATORS,
    BDI_HISTORICAL_EXCHANGE,
    BDI_INSTRUMENT_REGISTRATION,
    BDI_REPODEBENTURE,
    BDI_REPURCHASE_DEALINGS,
    BDI_STOCK,
    BDI_STOCKS_SUMMARY,
)
from opendata_b3._internal.config.contracts.platforms import (
    TRADING_HOURS_COMMODITIES_FUTURES,
    TRADING_HOURS_CRYPTO_FUTURES,
    TRADING_HOURS_EXCHANGE_RATE_FUTURES,
    TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_AFTER_EXERCISE_DATE,
    TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE,
    TRADING_HOURS_OPTIONS_EXERCISE,
    TRADING_HOURS_OTC,
    TRADING_HOURS_PMI_FUTURE,
    TRADING_HOURS_REAL_DENOMINATED_INTEREST_RATES,
    TRADING_HOURS_STOCK_INDEX_FUTURES,
    TRADING_HOURS_STOCKS,
    TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES,
)
from opendata_b3._internal.config.contracts.search_trading_session import (
    DERIVATIVES_MARKET_SWAP_MARKET_RATES,
    INDEX_REPORT,
    INSTRUMENTS_FILE,
    INSTRUMENTS_FILE_ADR,
    INSTRUMENTS_FILE_BTC,
    INSTRUMENTS_FILE_CSH,
    INSTRUMENTS_FILE_DRVS_OPTN_EXRC,
    INSTRUMENTS_FILE_EQTY,
    INSTRUMENTS_FILE_EQTY_FWD,
    INSTRUMENTS_FILE_EXRC_EQTS,
    INSTRUMENTS_FILE_FIC,
    INSTRUMENTS_FILE_FUTR_CTRCTS,
    INSTRUMENTS_FILE_FXD_INCM,
    INSTRUMENTS_FILE_FXD_INCM_NON_TRDBL,
    INSTRUMENTS_FILE_INTL_BD,
    INSTRUMENTS_FILE_NTL_BD,
    INSTRUMENTS_FILE_OPTN_ON_EQTS,
    INSTRUMENTS_FILE_OPTN_ON_SPOT_AND_FUTURES,
    INSTRUMENTS_FILE_OTC,
    INSTRUMENTS_FILE_STRTGY,
    INSTRUMENTS_LAYOUT_META,
    PRICE_REPORT,
    PRIMITIVE_RISK_FACTORS,
)
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    FileContract,
    find_file_problems,
)


__all__ = [
    "BDI_BTB_LENDING_OPEN_POSITIONS",
    "BDI_BTB_LOAN_BALANCE",
    "BDI_CONSOLIDATED_RECORDS",
    "BDI_ECONOMIC_INDICATORS",
    "BDI_DI_OVER",
    "BDI_HISTORICAL_EXCHANGE",
    "BDI_STOCK",
    "BDI_INSTRUMENT_REGISTRATION",
    "BDI_REPODEBENTURE",
    "BDI_REPURCHASE_DEALINGS",
    "BDI_STOCKS_SUMMARY",
    "DERIVATIVES_MARKET_SWAP_MARKET_RATES",
    "INDEX_REPORT",
    "INSTRUMENTS_FILE",
    "INSTRUMENTS_FILE_ADR",
    "INSTRUMENTS_FILE_BTC",
    "INSTRUMENTS_FILE_CSH",
    "INSTRUMENTS_FILE_DRVS_OPTN_EXRC",
    "INSTRUMENTS_FILE_EQTY",
    "INSTRUMENTS_FILE_EQTY_FWD",
    "INSTRUMENTS_FILE_EXRC_EQTS",
    "INSTRUMENTS_FILE_FIC",
    "INSTRUMENTS_FILE_FUTR_CTRCTS",
    "INSTRUMENTS_FILE_FXD_INCM",
    "INSTRUMENTS_FILE_FXD_INCM_NON_TRDBL",
    "INSTRUMENTS_FILE_INTL_BD",
    "INSTRUMENTS_FILE_NTL_BD",
    "INSTRUMENTS_FILE_OPTN_ON_EQTS",
    "INSTRUMENTS_FILE_OPTN_ON_SPOT_AND_FUTURES",
    "INSTRUMENTS_FILE_OTC",
    "INSTRUMENTS_FILE_STRTGY",
    "INSTRUMENTS_LAYOUT_META",
    "PRICE_REPORT",
    "PRIMITIVE_RISK_FACTORS",
    "TRADING_HOURS_COMMODITIES_FUTURES",
    "TRADING_HOURS_CRYPTO_FUTURES",
    "TRADING_HOURS_EXCHANGE_RATE_FUTURES",
    "TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_AFTER_EXERCISE_DATE",
    "TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE",
    "TRADING_HOURS_OPTIONS_EXERCISE",
    "TRADING_HOURS_OTC",
    "TRADING_HOURS_PMI_FUTURE",
    "TRADING_HOURS_REAL_DENOMINATED_INTEREST_RATES",
    "TRADING_HOURS_STOCKS",
    "TRADING_HOURS_STOCK_INDEX_FUTURES",
    "TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES",
    "ContractError",
    "FileContract",
    "find_file_problems",
]
