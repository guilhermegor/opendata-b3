"""Data contract — B3 FX market, traded rates (``CT{yymmdd}``).

Pinned to B3's layout document "Layout Mercado de Câmbio - Taxas Praticadas, Parâmetros de
Abertura e Operações Contratadas" (``Ctaammdd.xls``): 16 fixed-width fields, 139 characters per
record. A live ``CT261207`` (3 records) matched the document on every position. Field 11 is the
document's "Código do cenário" — ``SCENARIO_CODE`` here.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


FX_MARKET_TRADED_RATES = FileContract(
    "FX Market Traded Rates",
    "fx_market_traded_rates",
    (
        "TRANSACTION_ID",
        "FILE_DATE",
        "RATES_TRADE_DATE",
        "RATES_SETTLEMENT_DATE",
        "RATE_MAX",
        "RATE_MIN",
        "RATE_AVG",
        "OPENING_TRADE_DATE",
        "OPENING_SETTLEMENT_DATE",
        "OPENING_RATE",
        "SCENARIO_CODE",
        "CONTRACTED_TRADE_DATE",
        "CONTRACTED_SETTLEMENT_DATE",
        "CONTRACTED_COUNT",
        "CONTRACTED_USD",
        "CONTRACTED_BRL",
    ),
    (),
    bool_full_column=True,
)
