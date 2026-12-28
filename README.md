<!-- readme-archetype: library -->
# opendata-b3

<p align="center"><img src="https://raw.githubusercontent.com/guilhermegor/opendata-b3/main/assets/hero.jpg" width="600" alt="Painel de cotações em LED de uma bolsa de valores, com números verdes e vermelhos sobre fundo escuro"></p>

[![Project Status: Active](https://www.repostatus.org/badges/latest/active.svg)](https://www.repostatus.org/#active)
![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)
[![PyPI](https://img.shields.io/pypi/v/opendata-b3.svg)](https://pypi.org/project/opendata-b3/)
[![Downloads](https://img.shields.io/pepy/dt/opendata-b3)](https://pepy.tech/projects/opendata-b3)
[![Docs](https://img.shields.io/badge/docs-latest-blue.svg)](https://guilhermegor.github.io/opendata-b3/)
[![Linting](https://img.shields.io/badge/linting-ruff_%7C_codespell-blue)](https://github.com/astral-sh/ruff)
[![Mypy](https://img.shields.io/badge/type--checked-mypy-blue)](https://mypy-lang.org)
![Test Coverage](https://raw.githubusercontent.com/guilhermegor/opendata-b3/main/coverage.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Open Issues](https://img.shields.io/github/issues/guilhermegor/opendata-b3)
![Contributions Welcome](https://img.shields.io/badge/contributions-welcome-darkgreen.svg)

<!-- slug: overview -->
## Visão geral

Biblioteca Python simples e eficiente para acessar os conjuntos de dados públicos da B3 (a bolsa
brasileira). Cada _reader_ transforma um pregão em um `pandas.DataFrame` tipado, validado por
contrato e com proveniência — valores monetários como `Decimal` exato, nunca um `float` com perda.

<!-- slug: features -->
## Funcionalidades

### Readers do Boletim Diário (BDI)

As tabelas do BDI são servidas por uma **API de POST** (`arquivos.b3.com.br/bdi`) — a consulta vai
no caminho da URL e o corpo é `{}`; um `GET` devolve 405. Os _readers_ já fazem isso.

<!-- readers:daily_bulletin:start -->
- [`BdiEquitiesGreatestDownsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/equities_greatest_downsides/) — as maiores baixas do pregão no mercado à vista (`InCashMarketBiggestLow`).
- [`BdiStocksSummaryReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_summary/) — o resumo por pregão do mercado à vista de ações (`DailyAverageStocks`).
- [`BdiDerivativesCallsMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_calls_most_traded/) — as opções de compra de maior volume no pregão (`OptionsPurshase`).
- [`BdiDerivativesSummaryVolumeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_summary_volume/) — os contratos de derivativos negociados no pregão e as médias diárias do mês, trimestre, semestre e ano, com e sem minis (`DailyAverageDerivatives2`).
- [`BdiBtbLendingOpenPositionsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_lending_open_positions/) — o retrato das posições em aberto de empréstimo de ativos (BTB) (`BTBLendingOpenPosition`).
- [`BdiBtbRenewalsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_renewals/) — as renovações de contratos de empréstimo de ativos (`Renewals`).
- [`BdiBtbLoanBalanceReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_loan_balance/) — o resumo diário dos empréstimos de ativos registrados (`BTBLoanBalance`).
- [`BdiBtbLoanTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/btb_loan_trades/) — os negócios de empréstimo de ativos (`BTBTrade`).
- [`BdiConsolidatedRecordsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_records/) — as negociações de renda fixa de balcão consolidadas por pregão (`ConsolidatedRecords`).
- [`BdiStocksTradedStrategiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_traded_strategies/) — os negócios com estratégias de opções (`NegotiStrategi`).
- [`BdiConsolidatedTradesDerivativesReader` e `BdiConsolidatedTradesDerivativesAfterReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_trades_derivatives/) — os negócios consolidados de derivativos de bolsa, no pregão regular e no não regular (`ConsolidatedTradesDerivatives`, `ConsolidatedTradesDerivativesAfter`).
- [`BdiDerivativesForwardsMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_forwards_most_traded/) — as ações de maior volume no mercado a termo no pregão (`Forward`).
- [`BdiAnalyticalFrameworkReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/analytical_framework/) — o quadro analítico das posições em aberto dos derivativos de bolsa: por mercado e ativo, os contratos em aberto e o valor de referência em mil reais (`AnalyticalFramework2`).
- [`BdiClearingAdrCustodyReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/clearing_adr_custody/) — as ações custodiadas do programa de ADR, por empresa e espécie (`Custody`).
- [`BdiCoeInventoryReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/coe_inventory/) — o estoque de Certificados de Operações Estruturadas (COE) (`COEInventory`).
- [`BdiSecuritiesDeadlineDepositiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/securities_deadline_deposities/) — os prazos para depositar títulos em custódia e ter direito ao provento (`DeadlineDepositSecurities`).
- [`BdiCoeRegistrationReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/coe_registration/) — o registro diário de Certificados de Operações Estruturadas (COE) (`COERegistration`).
- [`BdiOtcInventoryCcpReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/otc_inventory_ccp/) — o estoque de derivativos de balcão liquidados com CCP (`OTCInventoryCCP`).
- [`BdiSecuritiesEarningsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/securities_earnings/) — os proventos creditados no pregão, por emissor e tipo (`ProventionCreditVariable`).
- [`BdiOtcInventoryWccpReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/otc_inventory_wccp/) — o estoque de derivativos de balcão sem CCP (`OTCInventoryWCCP`).
- [`BdiOtcRegistrationCcpReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/otc_registration_ccp/) — o registro diário de derivativos de balcão com CCP (`OTCRegistrationCCP`).
- [`BdiSwapFlexReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/swap_flex/) — os negócios de swap de renda fixa do pregão, por vencimento (`SwapFlex`).
- [`BdiOtcRegistrationWccpReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/otc_registration_wccp/) — o registro diário de derivativos de balcão sem CCP (`OTCRegistrationWCCP`).
- [`BdiDerivativesCropStatisticsCoffee45Reader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_crop_statistics_coffee_45/) — as estatísticas de safra dos lotes de café Arábica 4/5 certificados e aprovados (`HarvestCoffeApprov`).
- [`BdiRegisterReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/register/) — o registro de instrumentos de renda fixa de balcão (`Register`).
- [`BdiIndexesDayBehaviorReader`, `BdiIndexesSharesBehaviorReader` e `BdiIndexesClosingEvolutionReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_closing_evolution/) — os preços do pregão, o comportamento das ações e a variação dos índices da B3 (`INDEXES`).
- [`BdiIndexesCompositionPortfoliosPreviewReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_composition_portfolios_preview/) — a composição de todas as carteiras de índices da B3, em um único quadro (`PreviaQuadrimestral`).
- [`BdiPreviaReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/previa/) — as prévias das carteiras teóricas dos índices da B3, em um único quadro (`Previa`).
- [`BdiStockReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stock/) — o estoque dos instrumentos de renda fixa de balcão registrados na B3 (`Stock`).
- [`BdiSaleOffReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/sale_off/) — a liquidação de renda fixa de balcão (`SaleOff`).
- [`BdiSharesInvesVolumReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/shares_inves_volum/) — a participação dos tipos de investidor no volume, acumulada no mês (`SharesInvesVolum`).
- [`BdiSharesInvesVolumMonthlyReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/shares_inves_volum_monthly/) — a participação mensal dos tipos de investidor por mercado (`SharesInvesVolumMonthly`).
- [`BdiIndexesOchlReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_ochl/) — os valores de referência (IOPV) das cotas dos ETFs no pregão (`IOPV`).
- [`BdiTdaReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/tda/) — os valores nominais dos TDA, publicados uma vez por mês (`TDA`).
- [`BdiDebenturesBusinessReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/debentures_business/) — os negócios de renda fixa realizados no Puma (`DebenturesBusiness`).
- [`BdiSecuritiesFungibleCustodyReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/securities_fungible_custody/) — os prazos de subscrição e cessão de direitos de ativos em custódia fungível (`FugibleCustody`).
- [`BdiDerivativesSummaryTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_summary_trades/) — o resumo das operações com derivativos no pregão, por linha de contrato (`DerivativesOperation2`).
- [`BdiOperationsSummaryReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/operations_summary/) — o resumo das operações do mercado de ações, por tipo de negociação e por índice (`StocksOperationSummary`).
- [`BdiStocksMonthlyVolumesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_monthly_volumes/) — o volume médio diário negociado em ações, mês a mês, em R$ milhões (`AverageChart`).
- [`BdiTradeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/trade/) — o negócio a negócio de renda fixa de balcão (`Trade`).
- [`BdiOpenPositionsEquitiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/open_positions_equities/) — as posições em aberto de futuros e opções (`OpenPositionsEquities`).
- [`BdiStocksForwardsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_forwards/) — as operações do mercado a termo de ações, por ativo e prazo (`ForwardMarket`).
- [`BdiDerivativesProductionBatchFormationConilonCoffeeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_production_batch_formation_conilon_coffee/) — os locais de formação dos lotes de café Conilon (`CNLDistrionCoffeLocation`).
- [`BdiEconomicIndicatorsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/economic_indicators/) — os indicadores de mercado que a B3 usa para precificar contratos futuros e de opções (`EconomicIndicators`).
- [`BdiDerivativesProductionBatchFormation45CoffeeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_production_batch_formation_45_coffee/) — os locais de formação dos lotes de café tipo 4/5 (`DistrionCoffeLocation`).
- [`BdiFlexibleOptionsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/flexible_options/) — as opções flexíveis de balcão: negócios, volume em R$, prêmio médio e preço de exercício médio por série (`FlexibleOptions`).
- [`BdiDerivativesCropStatisticsCoffeeConilonReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_crop_statistics_coffee_conilon/) — as estatísticas de safra dos lotes de café Conilon certificados e aprovados (`CNLHarvestCoffeApprov`).
- [`BdiEletronicTermReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/eletronic_term/) — o termo eletrônico de câmbio: negócios e volume em R$ e US$ por vencimento (`EletronicTerm`).
- [`BdiCnlValidLotsSettleReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/cnl_valid_lots_settle/) — os lotes de café Conilon aptos a liquidar um contrato futuro (`CNLValidLotsSettle`).
- [`BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_valid_lots_settlement_arabica_coffee_contracts/) — os lotes de café Arábica aptos a liquidar um contrato futuro (`ValidLotsSettle`).
- [`BdiRepodebentureReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/repodebenture/) — as negociações compromissadas com debêntures (`Repodebenture`).
- [`BdiStocksMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_most_traded/) — as ações mais negociadas no mercado à vista (`InCash`).
- [`BdiDiOverReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/di_over/) — a taxa DI over (depósito interfinanceiro de um dia) de cada pregão (`DIover`).
- [`BdiEquitiesGreatestUpsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/equities_greatest_upsides/) — as maiores altas do pregão no mercado à vista (`InCashMarketBiggestHighs`).
- [`BdiHistoricalExchangeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/historical_exchange/) — as taxas de câmbio oficiais do Banco Central sob a Resolução BCB nº 120 (`HistoricalExchange`), com cinco anos de histórico.
- [`BdiIndexesIbovGreatestDownsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_ibov_greatest_downsides/) — as maiores baixas entre as ações do IBOVESPA (`IbovespaStockBiggestLow`).
- [`BdiIndexesIbovGreatestUpsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_ibov_greatest_upsides/) — as maiores altas entre as ações do IBOVESPA (`IbovespaStockBiggestHighs`).
- [`BdiInstrumentRegistrationReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/instrument_registration/) — o cadastro dos instrumentos de renda fixa de balcão (`InstrumentRegistration`).
- [`BdiTickByTickDerivativesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/tick_by_tick_derivatives/) — todos os negócios do pregão em derivativos de bolsa, um por linha, em blocos de tamanho limitado.
- [`BdiInstrumentsDerivativesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/instruments_derivatives/) — o cadastro dos instrumentos derivativos de bolsa (`InstrumentsDerivatives`).
- [`BdiInstrumentsEquitiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/instruments_equities/) — o cadastro dos instrumentos de ações e afins (`InstrumentsEquities`).
- [`BdiConsolidatedTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_trades/) — os negócios consolidados do pregão por instrumento (`TradeInformationConsolidatedFile`), via `arquivos.b3.com.br/api/download`: preços, quantidade de negócios e volume financeiro.
- [`BdiTickByTickVariableIncomeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/tick_by_tick_variable_income/) — todos os negócios do pregão em renda variável (ações e opções sobre elas), um por linha, em blocos de tamanho limitado.
- [`BdiRepurchaseDealingsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/repurchase_dealings/) — as negociações compromissadas de renda fixa (`RepurchaseDealings`).
- [`BdiConsolidatedTradesAfterMktReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_trades_after_mkt/) — os negócios consolidados do after-market por instrumento (`TradeInformationConsolidatedAfterHoursFile`), via `arquivos.b3.com.br/api/download`: preços, quantidade de negócios e volume financeiro.
- [`BdiDerivativesPutsMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_puts_most_traded/) — as opções de venda de maior volume no pregão (`OptionsSelling`).
<!-- readers:daily_bulletin:end -->

### Readers da Pesquisa por Pregão

O arquivo de instrumentos do pregão (`IN{aammdd}.zip`, BVBG.028.02) é **um download lido de dezoito
formas**: cada registro aninha os seus campos sob exatamente um de 20 blocos `InstrmInf`. O
_download_ é um zip dentro de um zip, com um XML por _snapshot_ intradiário do pregão — todo
_reader_ lê o de maior `CreDtAndTm`, o definitivo, porque os _snapshots_ são cumulativos, e
confere a contagem de registros que o próprio arquivo declara, para que um download incompleto
não passe por pregão pequeno.

<!-- readers:search_trading_session:start -->
- [`EquitiesFeePublicInformationReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/equities_fee_public_information/) — tarifas públicas de renda variável do `TX` (BVBG.072, mensal).
- [`FeeDailyUnitCostReader`, `FeeUnitCostReader`, `VariableFeesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/fee_files/) — tarifação do `DI`, `UN` e `VA` (custo unitário diário, custo unitário e informações variáveis).
- [`IndexReportReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/index_report/) — índices, IOPV de ETFs e preço de referência de BDRs do `IR{aammdd}.zip`, numa só tabela.
- [`InstrumentsFileReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file/) — todos os tipos sob o layout de 52 colunas publicado pela B3.
- **Por tipo**, cada um com a lista *completa* de campos do seu bloco:
  [`InstrumentsFileEqtyReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_eqty/) (ações),
  [`InstrumentsFileOptnOnEqtsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_optn_on_eqts/) (opções sobre ações),
  [`InstrumentsFileOptnOnSpotAndFuturesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_optn_on_spot_and_futures/) (opções sobre disponível e futuros),
  [`InstrumentsFileExrcEqtsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_exrc_eqts/) (exercício de opções),
  [`InstrumentsFileEqtyFwdReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_eqty_fwd/) (termo de ações),
  [`InstrumentsFileFxdIncmReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_fxd_incm/) (renda fixa),
  [`InstrumentsFileAdrReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_adr/) (ADRs),
  [`InstrumentsFileBtcReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_btc/) (BTC),
  [`InstrumentsFileFutrCtrctsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_futr_ctrcts/) (contratos futuros),
  [`InstrumentsFileDrvsOptnExrcReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_drvs_optn_exrc/) (exercício de opções sobre derivativos),
  [`InstrumentsFileStrtgyReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_strtgy/) (estratégias, com as duas pernas),
  [`InstrumentsFileNtlBdReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_ntl_bd/) (títulos públicos nacionais),
  [`InstrumentsFileIntlBdReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_intl_bd/) (títulos internacionais),
  [`InstrumentsFileFxdIncmNonTrdblReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_fxd_incm_non_trdbl/) (renda fixa não negociável),
  [`InstrumentsFileOtcReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_otc/) (balcão),
  [`InstrumentsFileCshReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_csh/) (disponível) e
  [`InstrumentsFileFicReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_fic/) (fundos de investimento).
- [`FxMarketTradedRatesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/fx_market/) e `FxMarketNetSettledVolumeReader` — câmbio: taxas praticadas, parâmetros de abertura e operações contratadas (`CT{aammdd}`) e volume líquido compensado (`CV{aammdd}`), com as colunas nomeadas como nos layouts da B3.
- [`TradableSecurityListReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/tradable_security_list/) — lista de instrumentos negociáveis (`SecurityList{aammdd}.zip`), com as 71 colunas do cabeçalho do CSV (tags FIX em `UPPER_SNAKE`).
- [`DerivativesMarketEconomicAgriculturalIndicatorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_economic_agricultural_indicators/) — indicadores econômicos e agropecuários do pregão, com a escala decimal de cada registro (`ID{aammdd}.ex_`, largura fixa).
- [`DerivativesMarketSwapMarketRatesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_swap_market_rates/) — taxas teóricas dos vértices das curvas de swap (`TS{aammdd}.ex_`, largura fixa).
- [`FixedIncomeReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/fixed_income/) — preço unitário e taxas dos ativos de renda fixa (`RF{aammdd}.ex_`; colunas inferidas).
- [`DerivativesMarketOptionReferencePremiumReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_option_reference_premium/) — prêmio de referência das opções de derivativos (`RE{aammdd}.ex_`, largura fixa).
- [`EquitiesOptionReferencePremiumsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/equities_option_reference_premiums/) — prêmio de referência das opções de ações e BDRs (`PE{aammdd}.ex_`).
- [`InstrumentsLayoutMetaReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_layout_meta/) — _snapshot_ tipado do layout autoritativo da B3, para o _datalake_ e para o job semanal de deriva de contrato.
- [`PriceReportReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/price_report/) — resumo de negociação de cada instrumento no dia, com preços, volumes e ajustes (`PR{aammdd}.zip`).
- [`DerivativesMarketMarginScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_margin_scenarios/) — cenários de margem para ativos líquidos (`CN{aammdd}.zip`).
- [`InstrumentsFileIndicatorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_indicators/) — instrumentos indicadores (`II{aammdd}.zip`).
- [`MaximumTheoreticalMarginReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/maximum_theoretical_margin/) — margem teórica máxima (`MT{aammdd}.zip`).
- [`PrimitiveRiskFactorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/primitive_risk_factors/) — fatores primitivos de risco (`FP{aammdd}.zip`).
- [`InstrumentGroupParametersReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instrument_group_parameters/) — parâmetros de grupos de instrumentos (`PG{aammdd}.zip`).
- [`MappingOtcInstrumentGroupsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/mapping_otc_instrument_groups/) — grupos de instrumentos otc (`MO{aammdd}.zip`).
- [`RiskFormulasReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/risk_formulas/) — fórmulas de risco (`FR{aammdd}.zip`).
- [`StandardizedInstrumentGroupsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/standardized_instrument_groups/) — agrupamento de instrumentos padronizados (`AI{aammdd}.zip`).
- [`SecuritiesMarketGovernmentSecuritiesPricesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/securities_market_government_securities_prices/) — preços referenciais (PU) dos títulos públicos: LTN, LFT, NTN-B, NTN-F e NTN-C (`PU{aammdd}.ex_`).
- [`SurfaceScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/surface_scenarios/) — superfície de volatilidade diária e cenários de estresse por fator de risco, lidos por _byte range_ do ZIP de 24 GB (`CenariosTipoSuperficie{aammdd}.zip`).
- [`DailyLiquidityLimitsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/daily_liquidity_limits/) — limites diários de liquidez por instrumento e câmara (`LD{aammdd}.zip`).
- [`OtherDailyLiquidityLimitsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/other_daily_liquidity_limits/) — limites de liquidez adicionais por instrumento e câmara (`LA{aammdd}.zip`).
- [`MappingStandardizedInstrumentGroupsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/mapping_standardized_instrument_groups/) — mapeamento dos grupos de instrumentos padronizados para fórmulas de risco e FPR (`MP{aammdd}.zip`).
- [`DerivativesMarketConsiderationFactorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_consideration_factors/) — fatores de ponderação por fator de risco e instrumento (`GL{aammdd}.zip`, largura fixa; a B3 não atualiza mais este arquivo).
- [`DerivativesMarketDollarSwapReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_dollar_swap/) — marcação a mercado de cada série do swap cambial (`MM{aammdd}.ex_`, largura fixa).
- [`CurveScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/curve_scenarios/) — cenários de risco do tipo curva, por fator, lidos por _byte range_ (`CenariosTipoCurva{aammdd}.zip`).
- [`SpotScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/spot_scenarios/) — cenários de risco do tipo spot, por fator, lidos por _byte range_ (`CenariosTipoSpot{aammdd}.zip`).
<!-- readers:search_trading_session:end -->

### Readers de Garantias
As listas de ativos que a câmara de _clearing_ da B3 aceita em garantia vêm de HTML estático e de ZIPs
com planilhas, lidos com HTTP simples, sem navegador _headless_. É o retrato do momento: não há
histórico, e só os limites de aceitação trazem o mês de referência, no nome do arquivo.

<!-- readers:warranties:start -->
- [`WarrantiesBrSovereignBondsReader`](https://guilhermegor.github.io/opendata-b3/api/warranties/warranties_br_sovereign_bonds/) — os títulos públicos federais aceitos em garantia (`Títulos Públicos Federais`), com o layout inferido do conteúdo real.
- [`WarrantiesInternationalSecuritiesReader`](https://guilhermegor.github.io/opendata-b3/api/warranties/warranties_international_securities/) — os títulos internacionais aceitos em garantia (`Títulos Internacionais`), com ADRs e ações dos EUA.
- [`WarrantiesStocksUnitsEtfsReader`](https://guilhermegor.github.io/opendata-b3/api/warranties/warranties_stocks_units_etfs/) — os limites de aceitação em garantia de ações, units, ETFs, BDRs, FIIs, ADRs e debêntures, do mês atual e do anterior.
<!-- readers:warranties:end -->

### Outras seções

- [Dados de mercado](https://guilhermegor.github.io/opendata-b3/api/market_data/) (`opendata_b3.market_data`): carteiras teóricas, companhias listadas, classificação setorial, proventos, ISIN e resumo mensal de negociação.
- [Arquivos de mercado](https://guilhermegor.github.io/opendata-b3/api/market_files/) (`opendata_b3.market_files`): vencimentos de opções, atualizações da Pesquisa por pregão, debêntures e sigma histórico.
- [Plataformas (PUMA)](https://guilhermegor.github.io/opendata-b3/api/platforms/) (`opendata_b3.platforms`): horários de negociação.

### Fidelidade por construção
- **Tipagem explícita** — toda coluna tipada na carga, nunca a inferência do pandas.
- **Decimais exatos** — dinheiro e qualquer valor cuja parte fracionária importa é `decimal.Decimal`, nunca um `float` binário.
- **Contratos** — uma fonte que remove uma coluna obrigatória falha de forma barulhenta com `ContractError`, verificado contra os layouts publicados pela própria B3.

### Proveniência & camada bronze
- Seis colunas de proveniência em todo _frame_ (`url`, `updated_at`, `source_key`, `package_version`, `ingestion_run_id`, `content_hash`).
- Passe `path_raw=` para reter cada página bruta da fonte para a camada bronze de um _datalake_.

<!-- slug: documentation -->
## Documentação

O site de documentação fica em https://guilhermegor.github.io/opendata-b3/. Para servi-lo localmente, rode
`bash bin/poe_exec.sh docs_serve`.

<!-- slug: getting-started -->
## Primeiros passos

O Python 3.11+ é o único pré-requisito; o `bin/venv.sh` instala o
[Poetry](https://python-poetry.org/) quando ele estiver ausente.

<!-- slug: install -->
### Instalação

#### Como dependência

```bash
pip install opendata-b3
```

#### Para desenvolver

```bash
git clone https://github.com/guilhermegor/opendata-b3.git
cd opendata-b3
bash bin/venv.sh
bash bin/poe_exec.sh init
```

<!-- slug: usage -->
### Uso

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiBtbLendingOpenPositionsReader

df = BdiBtbLendingOpenPositionsReader(date(2025, 1, 2)).read()
print(df[["TCKR_SYMB", "STOCK_BALANCE", "BALANCE"]].head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Veja a [documentação](https://guilhermegor.github.io/opendata-b3/) para cada _reader_
e mais receitas.

<!-- slug: project-structure -->
## Estrutura do projeto

```text
opendata-b3/
├── .github/
│   ├── workflows/
│   ├── CODEOWNERS
│   └── PULL_REQUEST_TEMPLATE.md
├── assets/
│   └── hero.jpg
├── bin/
├── docs/
├── src/opendata_b3/
│   ├── daily_bulletin/          # readers do Boletim Diário do Pregão (BDI)
│   ├── search_trading_session/  # readers da Pesquisa por Pregão
│   ├── market_data/             # readers de dados de mercado
│   ├── market_files/            # readers de arquivos de mercado
│   ├── platforms/               # readers das plataformas (PUMA)
│   ├── warranties/              # readers de garantias
│   ├── config.py                # tipos públicos: RetryPolicy e LogEmitter
│   └── _internal/               # privado: contracts, utils, ports
├── tests/
│   ├── unit/
│   └── integration/
├── LICENSE
├── poe_tasks*.toml
├── poetry.lock
├── pyproject.toml
├── README.md
└── requirements.txt
```

<!-- slug: development -->
## Desenvolvimento

```bash
bash bin/poe_exec.sh unit_tests
bash bin/poe_exec.sh integration_tests
bash bin/poe_exec.sh lint
```

<!-- slug: public-api -->
## API pública

Cada _reader_ é importado pela sua **macro-seção** (`opendata_b3.daily_bulletin`,
`opendata_b3.search_trading_session`, …) — a única forma pública. A raiz do pacote não exporta
_readers_.

> ⚠️ **Mudança na 0.3.0** — duas colunas do arquivo de instrumentos foram **renomeadas**, porque um
> mesmo campo vinha publicado com dois nomes diferentes entre _readers_ do mesmo arquivo, quebrando
> um `UNION ALL` sobre a família ([#165](https://github.com/guilhermegor/opendata-b3/issues/165)).
> Só o **nome da coluna** mudou — caminho de origem e valores são os mesmos.
>
> | Reader | Antes | Agora |
> |---|---|---|
> | `InstrumentsFileFxdIncmReader` | `TP` | `UNDRLYG_INSTRM_ID_TP` |
> | `InstrumentsFileExrcEqtsReader` | `TP` | `OPTN_EXRC_INSTRM_ID_TP` |
>
> O `TP` de `InstrumentsFileIntlBdReader` **não** muda: ali é o _tag_ `Tp` de verdade do bloco.

> ⚠️ **Mudança na 0.2.0** — até a 0.1.x cada _reader_ também era reexportado de forma plana na raiz
> (`from opendata_b3 import BdiBtbLendingOpenPositionsReader`). Isso **foi removido**: com seis
> macro-seções e ~105 datasets previstos, a raiz viraria uma lista de mais de cem nomes. Troque o
> _import_ pela seção correspondente.

<!-- slug: publishing -->
## Publicação

Os lançamentos são feitos pelos workflows de release em `.github/workflows/`; a tag do git é a versão. Veja
[Fazendo releases](https://github.com/guilhermegor/opendata-b3/blob/main/docs/contributing.md#fazendo-releases).

<!-- slug: contributing -->
## Contribuindo

Veja o [CONTRIBUTING.md](https://github.com/guilhermegor/opendata-b3/blob/main/CONTRIBUTING.md) para as regras de branch, commit e revisão.

<!-- slug: license -->
## Licença

Este projeto é licenciado sob a Licença MIT; veja [LICENSE](https://github.com/guilhermegor/opendata-b3/blob/main/LICENSE).

<!-- slug: authors -->
## Autores

- guilhermegor — [GitHub](https://github.com/guilhermegor) | [LinkedIn](https://www.linkedin.com/in/guilhermegor)

<!-- slug: useful-links -->
## Links úteis

- [Repositório no GitHub](https://github.com/guilhermegor/opendata-b3)
- [Rastreador de issues](https://github.com/guilhermegor/opendata-b3/issues)
- [Documentação](https://guilhermegor.github.io/opendata-b3/)

---

<sub>Gerado a partir do template lib-minimal via [BlueprintX](https://github.com/guilhermegor/blueprintx). Biblioteca comunitária e não oficial, sem vínculo com a B3. Imagem de capa: [Pixabay no Pexels](https://www.pexels.com/pt-br/foto/conselho-da-bolsa-de-valores-210607/).</sub>
