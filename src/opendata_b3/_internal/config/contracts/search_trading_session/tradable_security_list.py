"""Data contract — B3 tradable security list (``SecurityList{yymmdd}.zip``).

Documented by B3's "Security Definition Report v1.0.1" PDF (layout of the file) and the B3 UMDF
specifications, which document ``OptPayoutType``. The real file matches the PDF's sample header
plus that one extra column; by the owner's decision of 2026-12-08 the CSV's own 71-column header
(FIX tags) is the contract, each tag in ``UPPER_SNAKE``.
Captured against ``SecurityList_261207-050002.csv`` (103,960
instruments). Columns that were empty on that date (``DATED_DATE``, ``START_DATE``, ``END_DATE``,
``NO_TICK_RULES``) stay in: the contract is the header, not the population. ``OptPayoutType`` is
in the file and was dropped by the migration seed.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADABLE_SECURITY_LIST = FileContract(
    "Tradable Security List",
    "tradable_security_list",
    (
        "SYMBOL",
        "SECURITY_ID",
        "SECURITY_IDSOURCE",
        "SECURITY_EXCHANGE",
        "NO_APPL_IDS",
        "APPL_ID",
        "PUT_OR_CALL",
        "PRODUCT",
        "CFICODE",
        "SECURITY_GROUP",
        "SECURITY_TYPE",
        "SECURITY_SUB_TYPE",
        "MATURITY_MONTH_YEAR",
        "MATURITY_DATE",
        "ISSUE_DATE",
        "COUNTRY_OF_ISSUE",
        "STRIKE_PRICE",
        "STRIKE_CURRENCY",
        "EXERCISE_STYLE",
        "CONTRACT_MULTIPLIER",
        "SECURITY_DESC",
        "CONTRACT_SETTL_MONTH",
        "DATED_DATE",
        "SETTL_TYPE",
        "SETTL_DATE",
        "PRICE_DIVISOR",
        "MIN_PRICE_INCREMENT",
        "TICK_SIZE_DENOMINATOR",
        "MIN_ORDER_QTY",
        "MAX_ORDER_QTY",
        "MULTI_LEG_MODEL",
        "MULTI_LEG_PRICE_METHOD",
        "INDEX_PCT",
        "NO_INSTR_ATTRIB",
        "INSTR_ATTRIB_TYPE",
        "INSTR_ATTRIB_VALUE",
        "START_DATE",
        "END_DATE",
        "NO_UNDERLYINGS",
        "UNDERLYING_SYMBOL",
        "UNDERLYING_SECURITY_ID",
        "UNDERLYING_SECURITY_IDSOURCE",
        "UNDERLYING_SECURITY_EXCHANGE",
        "INDEX_THEORETICAL_QTY",
        "CURRENCY",
        "SETTL_CURRENCY",
        "SECURITY_STRATEGY_TYPE",
        "ASSET",
        "NO_SHARES_ISSUED",
        "SECURITY_VALIDITY_TIMESTAMP",
        "MARKET_SEGMENT_ID",
        "GOVERNANCE_INDICATOR",
        "CORPORATE_ACTION_EVENT_ID",
        "SECURITY_MATCH_TYPE",
        "NO_LEGS",
        "LEG_SYMBOL",
        "LEG_SECURITY_ID",
        "LEG_SECURITY_IDSOURCE",
        "LEG_SECURITY_TYPE",
        "LEG_SECURITY_EXCHANGE",
        "LEG_RATIO_QTY",
        "LEG_SIDE",
        "NO_TICK_RULES",
        "NO_LOT_TYPE_RULES",
        "LOT_TYPE",
        "MIN_LOT_SIZE",
        "IMPLIED_MARKET_INDICATOR",
        "MIN_CROSS_QTY",
        "OPT_PAYOUT_TYPE",
        "ISINNUMBER",
        "CLEARING_HOUSE_ID",
    ),
    (),
    bool_full_column=True,
)
