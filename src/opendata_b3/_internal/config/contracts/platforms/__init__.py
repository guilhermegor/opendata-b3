"""Data contracts for the platforms (PUMA trading system) section.

Mirrors ``src/opendata_b3/platforms/`` one-for-one: a reader ``platforms/<dataset>.py`` has its
contract at ``config/contracts/platforms/<dataset>.py``. One contract per file; this aggregator
re-exports them so the parent ``contracts`` package imports from one place.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_commodities_futures import (
    TRADING_HOURS_COMMODITIES_FUTURES,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_crypto_futures import (
    TRADING_HOURS_CRYPTO_FUTURES,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_exchange_rate_futures import (
    TRADING_HOURS_EXCHANGE_RATE_FUTURES,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_exercise_blocking_options_after_exercise_date import (  # noqa: E501
    TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_AFTER_EXERCISE_DATE,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_exercise_blocking_options_before_exercise_date import (  # noqa: E501
    TRADING_HOURS_EXERCISE_BLOCKING_OPTIONS_BEFORE_EXERCISE_DATE,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_options_exercise import (
    TRADING_HOURS_OPTIONS_EXERCISE,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_otc import (
    TRADING_HOURS_OTC,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_pmi_future import (
    TRADING_HOURS_PMI_FUTURE,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_real_denominated_interest_rates import (  # noqa: E501
    TRADING_HOURS_REAL_DENOMINATED_INTEREST_RATES,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_stock_index_futures import (
    TRADING_HOURS_STOCK_INDEX_FUTURES,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_stocks import (
    TRADING_HOURS_STOCKS,
)
from opendata_b3._internal.config.contracts.platforms.trading_hours_usdollar_denominated_interest_rates_futures import (  # noqa: E501
    TRADING_HOURS_USDOLLAR_DENOMINATED_INTEREST_RATES_FUTURES,
)


__all__ = [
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
]
