"""Pesquisa por Pregão — B3's per-trading-session file downloads.

Source: ``www.b3.com.br/pesquisapregao/download?filelist=<CODE>{yymmdd}.zip``. At 42 datasets
this is the library's largest macro-section, and every member is a genuine **file** download
(mostly ZIPs holding one or more tabular members), which is why it carries a section-local
Template-Method base (``_base_pregao_reader``) built around download → locate member → read.

Includes the ``IN`` instruments file and its seventeen variants, ``PR`` (price report), ``IR``
(index report), and the derivatives/equities/fee/FX families.

**The instruments family is one download, eighteen readers.** ``IN{yymmdd}.zip`` holds a single
BVBG.028.02 XML in which every ``<Instrm>`` record nests its type-specific fields under exactly
one of 20 ``<InstrmInf>`` sub-blocks. :class:`InstrumentsFileReader` flattens every record on
B3's published 52-column UP2DATA layout; each ``InstrumentsFile<Type>Reader`` keeps the records
of one sub-block and maps that block's **complete** field list — more columns, one instrument
type. They share ``_base_instruments_file_reader`` and therefore one lifecycle.

Every concrete reader is public from **this section path, and only from here** — ``from
opendata_b3.search_trading_session import InstrumentsFileReader``. The package root exports no
readers (issue #163, 0.2.0).
"""

from opendata_b3.search_trading_session.daily_liquidity_limits import DailyLiquidityLimitsReader
from opendata_b3.search_trading_session.derivatives_market_economic_agricultural_indicators import (  # noqa: E501
    DerivativesMarketEconomicAgriculturalIndicatorsReader,
)
from opendata_b3.search_trading_session.derivatives_market_margin_scenarios import (
    DerivativesMarketMarginScenariosReader,
)
from opendata_b3.search_trading_session.derivatives_market_swap_market_rates import (
    DerivativesMarketSwapMarketRatesReader,
)
from opendata_b3.search_trading_session.fee_daily_unit_cost import FeeDailyUnitCostReader
from opendata_b3.search_trading_session.fee_unit_cost import FeeUnitCostReader
from opendata_b3.search_trading_session.fixed_income import FixedIncomeReader
from opendata_b3.search_trading_session.fx_market_net_settled_volume import (
    FxMarketNetSettledVolumeReader,
)
from opendata_b3.search_trading_session.fx_market_traded_rates import FxMarketTradedRatesReader
from opendata_b3.search_trading_session.index_report import IndexReportReader
from opendata_b3.search_trading_session.instrument_group_parameters import (
    InstrumentGroupParametersReader,
)
from opendata_b3.search_trading_session.instruments_file import InstrumentsFileReader
from opendata_b3.search_trading_session.instruments_file_adr import InstrumentsFileAdrReader
from opendata_b3.search_trading_session.instruments_file_btc import InstrumentsFileBtcReader
from opendata_b3.search_trading_session.instruments_file_csh import InstrumentsFileCshReader
from opendata_b3.search_trading_session.instruments_file_drvs_optn_exrc import (
    InstrumentsFileDrvsOptnExrcReader,
)
from opendata_b3.search_trading_session.instruments_file_eqty import InstrumentsFileEqtyReader
from opendata_b3.search_trading_session.instruments_file_eqty_fwd import (
    InstrumentsFileEqtyFwdReader,
)
from opendata_b3.search_trading_session.instruments_file_exrc_eqts import (
    InstrumentsFileExrcEqtsReader,
)
from opendata_b3.search_trading_session.instruments_file_fic import InstrumentsFileFicReader
from opendata_b3.search_trading_session.instruments_file_futr_ctrcts import (
    InstrumentsFileFutrCtrctsReader,
)
from opendata_b3.search_trading_session.instruments_file_fxd_incm import (
    InstrumentsFileFxdIncmReader,
)
from opendata_b3.search_trading_session.instruments_file_fxd_incm_non_trdbl import (
    InstrumentsFileFxdIncmNonTrdblReader,
)
from opendata_b3.search_trading_session.instruments_file_indicators import (
    InstrumentsFileIndicatorsReader,
)
from opendata_b3.search_trading_session.instruments_file_intl_bd import InstrumentsFileIntlBdReader
from opendata_b3.search_trading_session.instruments_file_ntl_bd import InstrumentsFileNtlBdReader
from opendata_b3.search_trading_session.instruments_file_optn_on_eqts import (
    InstrumentsFileOptnOnEqtsReader,
)
from opendata_b3.search_trading_session.instruments_file_optn_on_spot_and_futures import (
    InstrumentsFileOptnOnSpotAndFuturesReader,
)
from opendata_b3.search_trading_session.instruments_file_otc import InstrumentsFileOtcReader
from opendata_b3.search_trading_session.instruments_file_strtgy import InstrumentsFileStrtgyReader
from opendata_b3.search_trading_session.instruments_layout_meta import InstrumentsLayoutMetaReader
from opendata_b3.search_trading_session.mapping_otc_instrument_groups import (
    MappingOtcInstrumentGroupsReader,
)
from opendata_b3.search_trading_session.mapping_standardized_instrument_groups import (
    MappingStandardizedInstrumentGroupsReader,
)
from opendata_b3.search_trading_session.maximum_theoretical_margin import (
    MaximumTheoreticalMarginReader,
)
from opendata_b3.search_trading_session.other_daily_liquidity_limits import (
    OtherDailyLiquidityLimitsReader,
)
from opendata_b3.search_trading_session.price_report import PriceReportReader
from opendata_b3.search_trading_session.primitive_risk_factors import PrimitiveRiskFactorsReader
from opendata_b3.search_trading_session.risk_formulas import RiskFormulasReader
from opendata_b3.search_trading_session.standardized_instrument_groups import (
    StandardizedInstrumentGroupsReader,
)
from opendata_b3.search_trading_session.surface_scenarios import SurfaceScenariosReader
from opendata_b3.search_trading_session.tradable_security_list import TradableSecurityListReader
from opendata_b3.search_trading_session.variable_fees import VariableFeesReader


__all__ = [
    "DerivativesMarketMarginScenariosReader",
    "DailyLiquidityLimitsReader",
    "DerivativesMarketEconomicAgriculturalIndicatorsReader",
    "DerivativesMarketSwapMarketRatesReader",
    "FeeDailyUnitCostReader",
    "FeeUnitCostReader",
    "IndexReportReader",
    "VariableFeesReader",
    "FixedIncomeReader",
    "FxMarketNetSettledVolumeReader",
    "FxMarketTradedRatesReader",
    "IndexReportReader",
    "InstrumentGroupParametersReader",
    "InstrumentsFileAdrReader",
    "InstrumentsFileBtcReader",
    "InstrumentsFileCshReader",
    "InstrumentsFileDrvsOptnExrcReader",
    "InstrumentsFileEqtyFwdReader",
    "InstrumentsFileEqtyReader",
    "InstrumentsFileExrcEqtsReader",
    "InstrumentsFileFicReader",
    "InstrumentsFileFutrCtrctsReader",
    "InstrumentsFileFxdIncmNonTrdblReader",
    "InstrumentsFileFxdIncmReader",
    "InstrumentsFileIndicatorsReader",
    "InstrumentsFileIntlBdReader",
    "InstrumentsFileNtlBdReader",
    "InstrumentsFileOptnOnEqtsReader",
    "InstrumentsFileOptnOnSpotAndFuturesReader",
    "InstrumentsFileOtcReader",
    "InstrumentsFileReader",
    "InstrumentsFileStrtgyReader",
    "InstrumentsLayoutMetaReader",
    "MaximumTheoreticalMarginReader",
    "MappingOtcInstrumentGroupsReader",
    "MappingStandardizedInstrumentGroupsReader",
    "OtherDailyLiquidityLimitsReader",
    "PriceReportReader",
    "PrimitiveRiskFactorsReader",
    "RiskFormulasReader",
    "StandardizedInstrumentGroupsReader",
    "SurfaceScenariosReader",
    "TradableSecurityListReader",
]
