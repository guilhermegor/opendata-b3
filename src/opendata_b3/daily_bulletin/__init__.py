"""Boletim Diário do Pregão (BDI) — B3's daily trading bulletin datasets.

Source: ``arquivos.b3.com.br/bdi/…``. This is the largest of the library's six macro-sections
(41 datasets), and the most homogeneous — every member is a CSV/ZIP download over the same
lifecycle — which is why it carries a section-local Template-Method base
(``_base_bdi_reader``) rather than each reader composing the seams itself.

Sub-families follow B3's own naming: ``btb`` (securities lending), ``derivatives``,
``equities``, ``fixed_income``, ``indexes``, ``securities``, ``stocks``, ``operations``.

Every concrete reader is public from **this section path, and only from here** — ``from
opendata_b3.daily_bulletin import BdiStocksSummaryReader``. The package root exports no readers
(issue #163, 0.2.0).
"""

from opendata_b3.daily_bulletin.analytical_framework import BdiAnalyticalFrameworkReader
from opendata_b3.daily_bulletin.btb_lending_open_positions import (
    BdiBtbLendingOpenPositionsReader,
)
from opendata_b3.daily_bulletin.btb_loan_balance import BdiBtbLoanBalanceReader
from opendata_b3.daily_bulletin.cnl_valid_lots_settle import BdiCnlValidLotsSettleReader
from opendata_b3.daily_bulletin.coe_inventory import BdiCoeInventoryReader
from opendata_b3.daily_bulletin.coe_registration import BdiCoeRegistrationReader
from opendata_b3.daily_bulletin.consolidated_records import BdiConsolidatedRecordsReader
from opendata_b3.daily_bulletin.consolidated_trades import BdiConsolidatedTradesReader
from opendata_b3.daily_bulletin.consolidated_trades_derivatives import (
    BdiConsolidatedTradesDerivativesAfterReader,
    BdiConsolidatedTradesDerivativesReader,
)
from opendata_b3.daily_bulletin.debentures_business import BdiDebenturesBusinessReader
from opendata_b3.daily_bulletin.derivatives_summary_trades import (
    BdiDerivativesSummaryTradesReader,
)
from opendata_b3.daily_bulletin.derivatives_summary_volume import (
    BdiDerivativesSummaryVolumeReader,
)
from opendata_b3.daily_bulletin.di_over import BdiDiOverReader
from opendata_b3.daily_bulletin.economic_indicators import BdiEconomicIndicatorsReader
from opendata_b3.daily_bulletin.eletronic_term import BdiEletronicTermReader
from opendata_b3.daily_bulletin.flexible_options import BdiFlexibleOptionsReader
from opendata_b3.daily_bulletin.historical_exchange import BdiHistoricalExchangeReader
from opendata_b3.daily_bulletin.instrument_registration import (
    BdiInstrumentRegistrationReader,
)
from opendata_b3.daily_bulletin.instruments_equities import BdiInstrumentsEquitiesReader
from opendata_b3.daily_bulletin.open_positions_equities import BdiOpenPositionsEquitiesReader
from opendata_b3.daily_bulletin.otc_inventory_ccp import BdiOtcInventoryCcpReader
from opendata_b3.daily_bulletin.otc_inventory_wccp import BdiOtcInventoryWccpReader
from opendata_b3.daily_bulletin.otc_registration_ccp import BdiOtcRegistrationCcpReader
from opendata_b3.daily_bulletin.otc_registration_wccp import BdiOtcRegistrationWccpReader
from opendata_b3.daily_bulletin.register import BdiRegisterReader
from opendata_b3.daily_bulletin.repodebenture import BdiRepodebentureReader
from opendata_b3.daily_bulletin.repurchase_dealings import BdiRepurchaseDealingsReader
from opendata_b3.daily_bulletin.sale_off import BdiSaleOffReader
from opendata_b3.daily_bulletin.stock import BdiStockReader
from opendata_b3.daily_bulletin.stocks_summary import BdiStocksSummaryReader
from opendata_b3.daily_bulletin.tda import BdiTdaReader
from opendata_b3.daily_bulletin.trade import BdiTradeReader


__all__ = [
    "BdiAnalyticalFrameworkReader",
    "BdiCoeInventoryReader",
    "BdiCoeRegistrationReader",
    "BdiOtcInventoryCcpReader",
    "BdiOtcInventoryWccpReader",
    "BdiOtcRegistrationCcpReader",
    "BdiOtcRegistrationWccpReader",
    "BdiRegisterReader",
    "BdiBtbLendingOpenPositionsReader",
    "BdiBtbLoanBalanceReader",
    "BdiConsolidatedRecordsReader",
    "BdiConsolidatedTradesDerivativesAfterReader",
    "BdiConsolidatedTradesDerivativesReader",
    "BdiConsolidatedTradesReader",
    "BdiEconomicIndicatorsReader",
    "BdiFlexibleOptionsReader",
    "BdiEletronicTermReader",
    "BdiCnlValidLotsSettleReader",
    "BdiDiOverReader",
    "BdiHistoricalExchangeReader",
    "BdiDebenturesBusinessReader",
    "BdiDerivativesSummaryTradesReader",
    "BdiDerivativesSummaryVolumeReader",
    "BdiOpenPositionsEquitiesReader",
    "BdiSaleOffReader",
    "BdiTdaReader",
    "BdiTradeReader",
    "BdiStockReader",
    "BdiInstrumentRegistrationReader",
    "BdiInstrumentsEquitiesReader",
    "BdiRepodebentureReader",
    "BdiRepurchaseDealingsReader",
    "BdiStocksSummaryReader",
]
