"""Plataformas — the PUMA trading system's schedules, read from B3's institutional pages.

Source: static, server-rendered tables under ``www.b3.com.br/.../solucoes/plataformas/
puma-trading-system/``. B3 publishes no layout file for them, so each reader pins the header of
the table it reads and fails when the page changes.

**Trading hours — one table, one reader.** Twelve readers cover eight pages and share one base
(``_base_trading_hours_reader``): the equities page (stocks and option exercise), the organised
OTC page, and the derivatives pages (commodities, cryptoassets, foreign exchange, indices,
interest rates, exercise and blocking of options). Times are text ``HH:MM``, with the page's
footnote markers in a ``INFERIDO_NOTAS_DE_RODAPE`` column.

Every concrete reader is public from **this section path, and only from here**.
"""

from opendata_b3.platforms.trading_hours_commodities_futures import (
    TradingHoursCommoditiesFuturesReader,
)
from opendata_b3.platforms.trading_hours_crypto_futures import TradingHoursCryptoFuturesReader
from opendata_b3.platforms.trading_hours_exchange_rate_futures import (
    TradingHoursExchangeRateFuturesReader,
)
from opendata_b3.platforms.trading_hours_exercise_blocking_options_after_exercise_date import (
    TradingHoursExerciseBlockingOptionsAfterExerciseDateReader,
)
from opendata_b3.platforms.trading_hours_exercise_blocking_options_before_exercise_date import (
    TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader,
)
from opendata_b3.platforms.trading_hours_options_exercise import TradingHoursOptionsExerciseReader
from opendata_b3.platforms.trading_hours_otc import TradingHoursOtcReader
from opendata_b3.platforms.trading_hours_pmi_future import TradingHoursPmiFutureReader
from opendata_b3.platforms.trading_hours_real_denominated_interest_rates import (
    TradingHoursRealDenominatedInterestRatesReader,
)
from opendata_b3.platforms.trading_hours_stock_index_futures import (
    TradingHoursStockIndexFuturesReader,
)
from opendata_b3.platforms.trading_hours_stocks import TradingHoursStocksReader
from opendata_b3.platforms.trading_hours_usdollar_denominated_interest_rates_futures import (
    TradingHoursUsdollarDenominatedInterestRatesFuturesReader,
)


__all__ = [
    "TradingHoursCommoditiesFuturesReader",
    "TradingHoursCryptoFuturesReader",
    "TradingHoursExchangeRateFuturesReader",
    "TradingHoursExerciseBlockingOptionsAfterExerciseDateReader",
    "TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader",
    "TradingHoursOptionsExerciseReader",
    "TradingHoursOtcReader",
    "TradingHoursPmiFutureReader",
    "TradingHoursRealDenominatedInterestRatesReader",
    "TradingHoursStockIndexFuturesReader",
    "TradingHoursStocksReader",
    "TradingHoursUsdollarDenominatedInterestRatesFuturesReader",
]
