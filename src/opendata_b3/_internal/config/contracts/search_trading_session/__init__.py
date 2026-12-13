"""Data contracts for the search_trading_session (Pesquisa por Pregão) section.

Mirrors ``src/opendata_b3/search_trading_session/`` one-for-one: a reader
``search_trading_session/<dataset>.py`` has its contract at
``config/contracts/search_trading_session/<dataset>.py``. The section folder already names the
macro-section, so the filename drops any redundant source prefix.

Convention: **one contract per file**, each defining a single ``FileContract`` instance; this
aggregator re-exports them so the parent ``contracts`` package (and callers) import from one place.

The ``instruments_file*`` family all describe the **same** ``IN{yymmdd}.zip`` download read
through different projections: ``INSTRUMENTS_FILE`` spans every instrument type on B3's published
52-column UP2DATA layout, while each ``INSTRUMENTS_FILE_<TYPE>`` covers one ``InstrmInf``
sub-block with that block's complete field list. A few dataset names are long enough that their
fully-qualified module path exceeds the line limit; those imports carry an explicit ``noqa``
rather than shortening a name away from the dataset it migrates.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.daily_liquidity_limits import (
    DAILY_LIQUIDITY_LIMITS,
)
from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_economic_agricultural_indicators import (  # noqa: E501
    DERIVATIVES_MARKET_ECONOMIC_AGRICULTURAL_INDICATORS,
)
from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_margin_scenarios import (  # noqa: E501
    DERIVATIVES_MARKET_MARGIN_SCENARIOS,
)
from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_swap_market_rates import (  # noqa: E501
    DERIVATIVES_MARKET_SWAP_MARKET_RATES,
)
from opendata_b3._internal.config.contracts.search_trading_session.fee_files import (
    FEE_DAILY_UNIT_COST,
    FEE_UNIT_COST,
    VARIABLE_FEES,
)
from opendata_b3._internal.config.contracts.search_trading_session.fixed_income import (
    FIXED_INCOME,
)
from opendata_b3._internal.config.contracts.search_trading_session.fx_market_net_settled_volume import (  # noqa: E501
    FX_MARKET_NET_SETTLED_VOLUME,
)
from opendata_b3._internal.config.contracts.search_trading_session.fx_market_traded_rates import (
    FX_MARKET_TRADED_RATES,
)
from opendata_b3._internal.config.contracts.search_trading_session.index_report import (
    INDEX_REPORT,
)
from opendata_b3._internal.config.contracts.search_trading_session.instrument_group_parameters import (  # noqa: E501
    INSTRUMENT_GROUP_PARAMETERS,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file import (
    INSTRUMENTS_FILE,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_adr import (
    INSTRUMENTS_FILE_ADR,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_btc import (
    INSTRUMENTS_FILE_BTC,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_csh import (
    INSTRUMENTS_FILE_CSH,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_drvs_optn_exrc import (  # noqa: E501
    INSTRUMENTS_FILE_DRVS_OPTN_EXRC,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_eqty import (
    INSTRUMENTS_FILE_EQTY,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_eqty_fwd import (  # noqa: E501
    INSTRUMENTS_FILE_EQTY_FWD,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_exrc_eqts import (  # noqa: E501
    INSTRUMENTS_FILE_EXRC_EQTS,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_fic import (
    INSTRUMENTS_FILE_FIC,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_futr_ctrcts import (  # noqa: E501
    INSTRUMENTS_FILE_FUTR_CTRCTS,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_fxd_incm import (  # noqa: E501
    INSTRUMENTS_FILE_FXD_INCM,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_fxd_incm_non_trdbl import (  # noqa: E501
    INSTRUMENTS_FILE_FXD_INCM_NON_TRDBL,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_indicators import (  # noqa: E501
    INSTRUMENTS_FILE_INDICATORS,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_intl_bd import (  # noqa: E501
    INSTRUMENTS_FILE_INTL_BD,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_ntl_bd import (
    INSTRUMENTS_FILE_NTL_BD,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_optn_on_eqts import (  # noqa: E501
    INSTRUMENTS_FILE_OPTN_ON_EQTS,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_optn_on_spot_and_futures import (  # noqa: E501
    INSTRUMENTS_FILE_OPTN_ON_SPOT_AND_FUTURES,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_otc import (
    INSTRUMENTS_FILE_OTC,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_file_strtgy import (
    INSTRUMENTS_FILE_STRTGY,
)
from opendata_b3._internal.config.contracts.search_trading_session.instruments_layout_meta import (
    INSTRUMENTS_LAYOUT_META,
)
from opendata_b3._internal.config.contracts.search_trading_session.mapping_otc_instrument_groups import (  # noqa: E501
    MAPPING_OTC_INSTRUMENT_GROUPS,
)
from opendata_b3._internal.config.contracts.search_trading_session.mapping_standardized_instrument_groups import (  # noqa: E501
    MAPPING_STANDARDIZED_INSTRUMENT_GROUPS,
)
from opendata_b3._internal.config.contracts.search_trading_session.maximum_theoretical_margin import (  # noqa: E501
    MAXIMUM_THEORETICAL_MARGIN,
)
from opendata_b3._internal.config.contracts.search_trading_session.other_daily_liquidity_limits import (  # noqa: E501
    OTHER_DAILY_LIQUIDITY_LIMITS,
)
from opendata_b3._internal.config.contracts.search_trading_session.price_report import (
    PRICE_REPORT,
)
from opendata_b3._internal.config.contracts.search_trading_session.primitive_risk_factors import (
    PRIMITIVE_RISK_FACTORS,
)
from opendata_b3._internal.config.contracts.search_trading_session.risk_formulas import (
    RISK_FORMULAS,
)
from opendata_b3._internal.config.contracts.search_trading_session.standardized_instrument_groups import (  # noqa: E501
    STANDARDIZED_INSTRUMENT_GROUPS,
)
from opendata_b3._internal.config.contracts.search_trading_session.surface_scenarios import (
    SURFACE_SCENARIOS,
)
from opendata_b3._internal.config.contracts.search_trading_session.tradable_security_list import (
    TRADABLE_SECURITY_LIST,
)


__all__ = [
    "DERIVATIVES_MARKET_MARGIN_SCENARIOS",
    "DAILY_LIQUIDITY_LIMITS",
    "DERIVATIVES_MARKET_ECONOMIC_AGRICULTURAL_INDICATORS",
    "DERIVATIVES_MARKET_SWAP_MARKET_RATES",
    "FEE_DAILY_UNIT_COST",
    "FEE_UNIT_COST",
    "FIXED_INCOME",
    "FX_MARKET_NET_SETTLED_VOLUME",
    "FX_MARKET_TRADED_RATES",
    "INDEX_REPORT",
    "VARIABLE_FEES",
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
    "INSTRUMENTS_FILE_INDICATORS",
    "INSTRUMENTS_LAYOUT_META",
    "MAXIMUM_THEORETICAL_MARGIN",
    "INSTRUMENT_GROUP_PARAMETERS",
    "MAPPING_OTC_INSTRUMENT_GROUPS",
    "MAPPING_STANDARDIZED_INSTRUMENT_GROUPS",
    "OTHER_DAILY_LIQUIDITY_LIMITS",
    "PRICE_REPORT",
    "PRIMITIVE_RISK_FACTORS",
    "RISK_FORMULAS",
    "STANDARDIZED_INSTRUMENT_GROUPS",
    "SURFACE_SCENARIOS",
    "TRADABLE_SECURITY_LIST",
]
