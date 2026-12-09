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
    BDI_ANALYTICAL_FRAMEWORK,
    BDI_BTB_LENDING_OPEN_POSITIONS,
    BDI_BTB_LOAN_BALANCE,
    BDI_COE_INVENTORY,
    BDI_COE_REGISTRATION,
    BDI_CONSOLIDATED_RECORDS,
    BDI_CONSOLIDATED_TRADES,
    BDI_DEBENTURES_BUSINESS,
    BDI_DI_OVER,
    BDI_ECONOMIC_INDICATORS,
    BDI_HISTORICAL_EXCHANGE,
    BDI_INSTRUMENT_REGISTRATION,
    BDI_OPEN_POSITIONS_EQUITIES,
    BDI_OTC_INVENTORY_CCP,
    BDI_OTC_INVENTORY_WCCP,
    BDI_OTC_REGISTRATION_CCP,
    BDI_OTC_REGISTRATION_WCCP,
    BDI_REGISTER,
    BDI_REPODEBENTURE,
    BDI_REPURCHASE_DEALINGS,
    BDI_SALE_OFF,
    BDI_STOCK,
    BDI_STOCKS_SUMMARY,
    BDI_TDA,
    BDI_TRADE,
)
from opendata_b3._internal.config.contracts.market_data import (
    THEORETICAL_PORTFOLIO_IBOV,
    THEORETICAL_PORTFOLIO_IBRA,
    THEORETICAL_PORTFOLIO_IBXL,
)
from opendata_b3._internal.config.contracts.market_files import HISTORICAL_SIGMA
from opendata_b3._internal.config.contracts.search_trading_session import (
    DAILY_LIQUIDITY_LIMITS,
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
    MAPPING_STANDARDIZED_INSTRUMENT_GROUPS,
    PRICE_REPORT,
    PRIMITIVE_RISK_FACTORS,
    SURFACE_SCENARIOS,
)
from opendata_b3._internal.utils.tabular_reader import (
    ContractError,
    FileContract,
    find_file_problems,
)


__all__ = [
    "HISTORICAL_SIGMA",
    "BDI_ANALYTICAL_FRAMEWORK",
    "BDI_COE_INVENTORY",
    "BDI_COE_REGISTRATION",
    "BDI_OTC_INVENTORY_CCP",
    "BDI_OTC_INVENTORY_WCCP",
    "BDI_OTC_REGISTRATION_CCP",
    "BDI_OTC_REGISTRATION_WCCP",
    "BDI_REGISTER",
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
    "BDI_CONSOLIDATED_TRADES",
    "DAILY_LIQUIDITY_LIMITS",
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
    "MAPPING_STANDARDIZED_INSTRUMENT_GROUPS",
    "PRICE_REPORT",
    "PRIMITIVE_RISK_FACTORS",
    "SURFACE_SCENARIOS",
    "THEORETICAL_PORTFOLIO_IBOV",
    "THEORETICAL_PORTFOLIO_IBRA",
    "THEORETICAL_PORTFOLIO_IBXL",
    "ContractError",
    "FileContract",
    "find_file_problems",
]
