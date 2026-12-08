"""Data contract — B3 tradable security list (``SecurityList{yymmdd}.zip``).

Documented by B3's "Security Definition Report v1.0.1" PDF (layout of the file) and the B3 UMDF
specifications, which document ``OptPayoutType``. The real file matches the PDF's sample header
plus that one extra column; by the owner's decision of 2026-12-08 the CSV's own 71-column header
(FIX tags) is the contract. Captured against ``SecurityList_261207-050002.csv`` (103,960
instruments). Columns that
were empty on that date (``DatedDate``, ``StartDate``, ``EndDate``, ``NoTickRules``) stay in:
the contract is the header, not the population. ``OptPayoutType`` is in the file and was dropped
by the migration seed.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADABLE_SECURITY_LIST = FileContract(
    "Tradable Security List",
    "tradable_security_list",
    (
        "Symbol",
        "SecurityID",
        "SecurityIDSource",
        "SecurityExchange",
        "NoApplIDs",
        "ApplID",
        "PutOrCall",
        "Product",
        "CFICode",
        "SecurityGroup",
        "SecurityType",
        "SecuritySubType",
        "MaturityMonthYear",
        "MaturityDate",
        "IssueDate",
        "CountryOfIssue",
        "StrikePrice",
        "StrikeCurrency",
        "ExerciseStyle",
        "ContractMultiplier",
        "SecurityDesc",
        "ContractSettlMonth",
        "DatedDate",
        "SettlType",
        "SettlDate",
        "PriceDivisor",
        "MinPriceIncrement",
        "TickSizeDenominator",
        "MinOrderQty",
        "MaxOrderQty",
        "MultiLegModel",
        "MultiLegPriceMethod",
        "IndexPct",
        "NoInstrAttrib",
        "InstrAttribType",
        "InstrAttribValue",
        "StartDate",
        "EndDate",
        "NoUnderlyings",
        "UnderlyingSymbol",
        "UnderlyingSecurityID",
        "UnderlyingSecurityIDSource",
        "UnderlyingSecurityExchange",
        "IndexTheoreticalQty",
        "Currency",
        "SettlCurrency",
        "SecurityStrategyType",
        "Asset",
        "NoSharesIssued",
        "SecurityValidityTimestamp",
        "MarketSegmentID",
        "GovernanceIndicator",
        "CorporateActionEventID",
        "SecurityMatchType",
        "NoLegs",
        "LegSymbol",
        "LegSecurityID",
        "LegSecurityIDSource",
        "LegSecurityType",
        "LegSecurityExchange",
        "LegRatioQty",
        "LegSide",
        "NoTickRules",
        "NoLotTypeRules",
        "LotType",
        "MinLotSize",
        "ImpliedMarketIndicator",
        "MinCrossQty",
        "OptPayoutType",
        "ISINNumber",
        "ClearingHouseID",
    ),
    (),
    bool_full_column=True,
)
