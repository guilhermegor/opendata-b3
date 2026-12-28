#!/usr/bin/env python
"""The BDI table catalog — every table B3 publishes, and what this project does about it.

B3's Boletim Diário serves its datasets as named tables under ``arquivos.b3.com.br/bdi/table``.
This module records **all of them**, each with the state it is in here: shipped, tracked by an
issue, or (transiently, until someone files one) uncovered.

## Why a versioned map instead of deriving it

The two sides speak different vocabularies and there is no mechanical bridge. This project's
backlog is keyed by the ``b3_*`` module names inherited from the stpstone monorepo
(``b3_bdi_derivatives_mark_to_market``); B3 keys by its own table names (``DerivativesMtM``). So
"is this table covered?" cannot be answered by matching strings — it needs a map somebody wrote
down once.

Worse, the backlog was **seeded from stpstone's coverage, not from B3's catalog**. Whatever
stpstone never wrapped was invisible: no issue, no reader, nothing red. The audit behind issue
#186 measured it — of B3's 69 tables, **32 had never been recorded anywhere**, including
``EconomicIndicators``, the table that a mistaken issue premise sent an implementation chasing.
A missing entry is a false negative: the suite stays green precisely because nothing is looking.

This file is the "looking". :mod:`check_bdi_catalog` compares it against B3's live index
(``GET /bdi/table/classifications``) and opens a tracking issue when they diverge — so the day B3
publishes a 70th table, it is *noticed* rather than silently absent for a year.

Maintainer-facing surface — English, like every other ``bin/`` module here.
"""

from __future__ import annotations

from typing import Final


#: Where B3 lists its own tables. The DATA route is a POST; this INDEX route is a **GET** and
#: answers 405 to a POST — the reverse of the readers' endpoint, and a trap worth naming here
#: rather than rediscovering. Host-only literals keep the check-urls hook from fetching it.
CLASSIFICATIONS_PATH: Final[str] = "/bdi/table/classifications"
BDI_HOST: Final[str] = "https://arquivos.b3.com.br"

#: States of a table. ``IMPLEMENTADA`` carries the module, from daily_bulletin; ``ISSUE`` the
#: tracking issue(s). There is deliberately **no** "uncovered" state in the data: a table
#: without a destination is exactly the defect this catalog exists to prevent, so the checker
#: treats a missing reference as an error rather than a legitimate value.
STATE_IMPLEMENTED: Final[str] = "IMPLEMENTADA"
STATE_ISSUE: Final[str] = "ISSUE"

#: table name → (friendly name in pt-BR, B3's classification, state, reference).
#: Ordered alphabetically so a diff shows an insertion, never a reshuffle.
BDI_TABLES: Final[dict[str, tuple[str, str, str, str]]] = {
    "AnalyticalFramework2": (
        "Quadro analítico das posições em aberto",
        "Derivativos de bolsa",
        STATE_IMPLEMENTED,
        "analytical_framework",
    ),
    "AverageChart": (
        "Médias diárias – volume em um ano (R$ em milhões)",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "stocks_monthly_volumes",
    ),
    "BTBLendingOpenPosition": (
        "Posições em aberto",
        "Empréstimos de ativos",
        STATE_IMPLEMENTED,
        "btb_lending_open_positions",
    ),
    "BTBLoanBalance": (
        "Empréstimos registrados",
        "Empréstimos de ativos",
        STATE_IMPLEMENTED,
        "btb_loan_balance",
    ),
    "BTBTrade": (
        "Negócios",
        "Empréstimos de ativos",
        STATE_IMPLEMENTED,
        "btb_loan_trades",
    ),
    "CNLDistrionCoffeLocation": (
        "Distribuição dos locais de formação de lotes café Conilon",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "derivatives_production_batch_formation_conilon_coffee",
    ),
    "CNLHarvestCoffeApprov": (
        "Estatísticas de safras dos lotes de cafés certificados - aprovados - café Conilon",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "derivatives_crop_statistics_coffee_conilon",
    ),
    "CNLValidLotsSettle": (
        "Lotes válidos para a liquidação de contratos - café Conilon",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "cnl_valid_lots_settle",
    ),
    "COEInventory": ("Estoque", "COE", STATE_IMPLEMENTED, "coe_inventory"),
    "COERegistration": ("Registro", "COE", STATE_IMPLEMENTED, "coe_registration"),
    "ConsolidatedRecords": (
        "Negociação consolidada",
        "Renda fixa",
        STATE_IMPLEMENTED,
        "consolidated_records",
    ),
    "ConsolidatedTradesDerivatives": (
        "Negócios consolidados do pregão",
        "Derivativos de bolsa",
        STATE_IMPLEMENTED,
        "consolidated_trades_derivatives",
    ),
    "ConsolidatedTradesDerivativesAfter": (
        "Negócios consolidados do pregão não regular",
        "Derivativos de bolsa",
        STATE_IMPLEMENTED,
        "consolidated_trades_derivatives",
    ),
    "ConsolidatedTradesEquities": (
        "Negócios consolidados do pregão",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "consolidated_trades",
    ),
    "ConsolidatedTradesRVAfter": (
        "Negócios consolidados do pregão não regular",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "consolidated_trades_after_mkt",
    ),
    "Custody": (
        "Ações custodiadas - programa de ADR",
        "Clearing e depositária",
        STATE_IMPLEMENTED,
        "clearing_adr_custody",
    ),
    "DIover": ("DI over", "Renda fixa", STATE_IMPLEMENTED, "di_over"),
    "DailyAverageDerivatives2": (
        "Derivativos",
        "Resumo",
        STATE_IMPLEMENTED,
        "derivatives_summary_volume",
    ),
    "DailyAverageStocks": ("Ações", "Resumo de ações", STATE_IMPLEMENTED, "stocks_summary"),
    "DeadlineDepositSecurities": (
        "Prazo para depósito de títulos",
        "Clearing e depositária",
        STATE_IMPLEMENTED,
        "securities_deadline_deposities",
    ),
    "DebenturesBusiness": (
        "Negócios de VM de renda fixa realizados no Puma",
        "Renda fixa",
        STATE_IMPLEMENTED,
        "debentures_business",
    ),
    "DerivativesMtM": (
        "Derivativos - mark to market",
        "Resumo",
        STATE_IMPLEMENTED,
        "../search_trading_session/derivatives_market_dollar_swap",
    ),
    "DerivativesOperation2": (
        "Derivativos - resumo das operações",
        "Resumo",
        STATE_IMPLEMENTED,
        "derivatives_summary_trades",
    ),
    "DistrionCoffeLocation": (
        "Distribuição dos locais de formação de lotes café tipo 4/5",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "derivatives_production_batch_formation_45_coffee",
    ),
    "EconomicIndicators": (
        "Indicadores econômicos",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "economic_indicators",
    ),
    "EletronicTerm": (
        "Termo eletrônico",
        "Derivativos de balcão",
        STATE_IMPLEMENTED,
        "eletronic_term",
    ),
    "FlexibleOptions": (
        "Opções flexíveis",
        "Derivativos de balcão",
        STATE_IMPLEMENTED,
        "flexible_options",
    ),
    "Forward": (
        "Ações mais negociadas - a termo",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "derivatives_forwards_most_traded",
    ),
    "ForwardMarket": ("Mercado a termo", "Resumo de ações", STATE_IMPLEMENTED, "stocks_forwards"),
    "FugibleCustody": (
        "Custódia fungível",
        "Clearing e depositária",
        STATE_IMPLEMENTED,
        "securities_fungible_custody",
    ),
    "HarvestCoffeApprov": (
        "Estatísticas de safras dos lotes de cafés certificados - aprovados - café Arábica 4/5",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "derivatives_crop_statistics_coffee_45",
    ),
    "HistoricalExchange": (
        "Histórico de taxas de câmbio (Resolução BCB nº 120)",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "historical_exchange",
    ),
    "INDEXES": (
        "Evolução dos índices",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "indexes_closing_evolution",
    ),
    "IOPV": (
        "Comportamento dos valores de referência das cotas dos ETFs (IOPV)",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "indexes_ochl",
    ),
    "IbovespaStockBiggestHighs": (
        "Ações do IBOVESPA - maiores altas",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "indexes_ibov_greatest_upsides",
    ),
    "IbovespaStockBiggestLow": (
        "Ações do IBOVESPA - maiores baixas",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "indexes_ibov_greatest_downsides",
    ),
    "InCash": (
        "Ações mais negociadas - à vista",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "stocks_most_traded",
    ),
    "InCashMarketBiggestHighs": (
        "Mercado à vista - maiores altas",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "equities_greatest_upsides",
    ),
    "InCashMarketBiggestLow": (
        "Mercado à vista - maiores baixas",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "equities_greatest_downsides",
    ),
    "InstrumentRegistration": (
        "Cadastro de instrumentos",
        "Renda fixa",
        STATE_IMPLEMENTED,
        "instrument_registration",
    ),
    "InstrumentsDerivatives": (
        "Cadastro de instrumentos",
        "Derivativos de bolsa",
        STATE_IMPLEMENTED,
        "instruments_derivatives",
    ),
    "InstrumentsEquities": (
        "Cadastro de instrumentos",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "instruments_equities",
    ),
    "MarginScenarios": (
        "Cenários de margem para ativos líquidos",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "../search_trading_session/derivatives_market_margin_scenarios",
    ),
    "NegotiStrategi": (
        "Negociação de estratégias",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "stocks_traded_strategies",
    ),
    "OTCInventoryCCP": (
        "Estoque com CCP",
        "Derivativos de balcão",
        STATE_IMPLEMENTED,
        "otc_inventory_ccp",
    ),
    "OTCInventoryWCCP": (
        "Estoque sem CCP",
        "Derivativos de balcão",
        STATE_IMPLEMENTED,
        "otc_inventory_wccp",
    ),
    "OTCRegistrationCCP": (
        "Registro com CCP",
        "Derivativos de balcão",
        STATE_IMPLEMENTED,
        "otc_registration_ccp",
    ),
    "OTCRegistrationWCCP": (
        "Registro sem CCP",
        "Derivativos de balcão",
        STATE_IMPLEMENTED,
        "otc_registration_wccp",
    ),
    "OpenPositionsEquities": (
        "Posições em aberto",
        "Derivativos de bolsa",
        STATE_IMPLEMENTED,
        "open_positions_equities",
    ),
    "OptionsPurshase": (
        "Ações mais negociadas - opções de compra",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "derivatives_calls_most_traded",
    ),
    "OptionsSelling": (
        "Ações mais negociadas - opções de venda",
        "Maiores oscilações",
        STATE_IMPLEMENTED,
        "derivatives_puts_most_traded",
    ),
    "Previa": (
        "Prévia das carteiras teóricas de índices",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "previa",
    ),
    "PreviaQuadrimestral": (
        "Composição das carteiras de índices",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "indexes_composition_portfolios_preview",
    ),
    "ProventionCreditVariable": (
        "Crédito de proventos",
        "Clearing e depositária",
        STATE_IMPLEMENTED,
        "securities_earnings",
    ),
    "Register": ("Registro", "Renda fixa", STATE_IMPLEMENTED, "register"),
    "Renewals": ("Renovações", "Empréstimos de ativos", STATE_IMPLEMENTED, "btb_renewals"),
    "Repodebenture": (
        "Debêntures negociações compromissadas",
        "Renda fixa",
        STATE_IMPLEMENTED,
        "repodebenture",
    ),
    "RepurchaseDealings": (
        "Negociações compromissadas",
        "Renda fixa",
        STATE_IMPLEMENTED,
        "repurchase_dealings",
    ),
    "SaleOff": ("Liquidação", "Renda fixa", STATE_IMPLEMENTED, "sale_off"),
    "SharesInvesVolum": (
        "Participação dos investidores",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "shares_inves_volum",
    ),
    "SharesInvesVolumMonthly": (
        "Participação dos investidores mensal",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "shares_inves_volum_monthly",
    ),
    "Stock": ("Estoque", "Renda fixa", STATE_IMPLEMENTED, "stock"),
    "StocksOperationSummary": (
        "Ações - resumo das operações",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "operations_summary",
    ),
    "SwapFlex": ("Swap", "Derivativos de balcão", STATE_IMPLEMENTED, "swap_flex"),
    "TDA": ("TDA - Valores nominais", "Renda fixa", STATE_IMPLEMENTED, "tda"),
    "TickByTickDerivatives": (
        "Negócio a negócio",
        "Derivativos de bolsa",
        STATE_IMPLEMENTED,
        "tick_by_tick_derivatives",
    ),
    "TickByTickVariableIncome": (
        "Negócio a negócio",
        "Resumo de ações",
        STATE_IMPLEMENTED,
        "tick_by_tick_variable_income",
    ),
    "Trade": ("Negócio a negócio", "Renda fixa", STATE_IMPLEMENTED, "trade"),
    "ValidLotsSettle": (
        "Lotes válidos para a liquidação de contratos - café Arábica",
        "Indicadores e informativos",
        STATE_IMPLEMENTED,
        "derivatives_valid_lots_settlement_arabica_coffee_contracts",
    ),
}
