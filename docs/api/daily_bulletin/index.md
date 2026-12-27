# **Boletim Diário do Pregão (BDI)**

A seção `opendata_b3.daily_bulletin` lê os conjuntos de dados do **Boletim Diário do Pregão** da B3,
servidos a partir de `arquivos.b3.com.br/bdi`. Cada conjunto é uma tabela JSON paginada; um _reader_
transforma um pregão em um `pandas.DataFrame` tipado, validado por contrato e com proveniência.

O serviço é uma **API de POST**: a consulta inteira viaja no caminho da URL e o corpo é um objeto
JSON vazio (`{}`). Um `GET` na mesma URL devolve **405 Method Not Allowed** — com ou sem _cookies_
e cabeçalhos de navegador, então é o método, não bloqueio de robô. Os _readers_ desta seção já
fazem isso; quem chama não precisa saber.

Duas irregularidades do formato que os _readers_ absorvem:

- **Linhas mais largas que o cabeçalho.** A `DailyAverageStocks` declara 4 colunas e envia 5
  posições por linha, a quinta sempre nula, enquanto a `EconomicIndicators` bate exato. Como o
  payload é posicional, o excedente não tem nome: ele é descartado **apenas** quando está vazio.
  Um valor de verdade sem coluna correspondente faz o _reader_ falhar alto, porque descartá-lo em
  silêncio é exatamente como uma coluna da fonte deixa de chegar sem nada ficar vermelho.
- **Janela de disponibilidade.** A resposta declara um `limitDate` por tabela (`"D-21"` na
  `EconomicIndicators`, por exemplo): o serviço só devolve os últimos dias. Um pedido fora da
  janela não é erro de código.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Posições em aberto de empréstimo de ativos](btb_lending_open_positions.md)** —
  `BdiBtbLendingOpenPositionsReader`: o retrato de fim de pregão do empréstimo de ativos (banco de
  títulos, "BTB"; tabela `BTBLendingOpenPosition`). Uma linha por instrumento ainda em aberto, com a
  quantidade emprestada, o preço médio de empréstimo e o saldo financeiro. **Contrato de coluna
  completa** (as 10 colunas da fonte, em ordem), verificado contra uma resposta ao vivo e o glossário
  oficial da B3.
- **[Renovações de empréstimo de ativos](btb_renewals.md)** —
  `BdiBtbRenewalsReader`: as renovações de contratos de empréstimo (tabela `Renewals`), com
  participantes doador e tomador. **Paginado de verdade**; layout inferido do payload ao vivo.
- **[Empréstimos registrados de empréstimo de ativos](btb_loan_balance.md)** —
  `BdiBtbLoanBalanceReader`: o resumo diário dos contratos de empréstimo registrados ou renovados
  manualmente (tabela `BTBLoanBalance`), com taxas de doador e tomador. **Paginado de verdade**:
  lê até a primeira página vazia.
- **[Negócios de empréstimo de ativos](btb_loan_trades.md)** —
  `BdiBtbLoanTradesReader`: os negócios individuais de empréstimo de ativos (tabela `BTBTrade`),
  com taxa, mercado e participantes doador e tomador. **Paginado de verdade**, com ordem `?sort=`;
  layout inferido do payload ao vivo.
- **[Negociação consolidada de renda fixa](consolidated_records.md)** —
  `BdiConsolidatedRecordsReader`: as negociações de renda fixa de balcão consolidadas por
  instrumento, data de liquidação e classificação do negócio (tabela `ConsolidatedRecords`).
  **Paginado e grande** (230 páginas em 04/12/2026), com ordem `?sort=` obrigatória.
- **[Negociação de estratégias](stocks_traded_strategies.md)** — `BdiStocksTradedStrategiesReader`:
  os negócios com estratégias de opções do pregão (tabela `NegotiStrategi`). Uma página; layout
  inferido do _payload_ ao vivo.
- **[Negócios consolidados de derivativos](consolidated_trades_derivatives.md)** —
  `BdiConsolidatedTradesDerivativesReader` e `BdiConsolidatedTradesDerivativesAfterReader`: uma
  linha por série de derivativo de bolsa, no pregão regular e no não regular.
- **[Ações mais negociadas no mercado a termo](derivatives_forwards_most_traded.md)** —
  `BdiDerivativesForwardsMostTradedReader`: o ranking das ações de maior volume no mercado a termo
  (tabela `Forward`). Uma página, sete colunas; layout inferido do _payload_ ao vivo.
- **[Quadro analítico das posições em aberto](analytical_framework.md)** — `BdiAnalyticalFrameworkReader`: o quadro analítico das posições em aberto dos derivativos de bolsa: por mercado e ativo, os contratos em aberto e o valor de referência em mil reais (tabela `AnalyticalFramework2`). Uma página por pregão.
- **[Ações custodiadas do programa de ADR](clearing_adr_custody.md)** —
  `BdiClearingAdrCustodyReader`: a quantidade de ações em custódia para o programa de ADR, por
  empresa e espécie (tabela `Custody`). Uma página por pregão; layout inferido do _payload_ ao vivo.
- **[COE, estoque](coe_inventory.md)** — `BdiCoeInventoryReader`: o estoque de Certificados de Operações Estruturadas (COE) (tabela `COEInventory`). Uma página por pregão.
- **[Prazo para depósito de títulos](securities_deadline_deposities.md)** —
  `BdiSecuritiesDeadlineDepositiesReader`: os prazos para depositar títulos em custódia e ter
  direito ao provento (tabela `DeadlineDepositSecurities`).
- **[COE, registro](coe_registration.md)** — `BdiCoeRegistrationReader`: o registro diário de Certificados de Operações Estruturadas (COE) (tabela `COERegistration`). Uma página por pregão.
- **[Derivativos de balcão, estoque com CCP](otc_inventory_ccp.md)** — `BdiOtcInventoryCcpReader`: o estoque de derivativos de balcão liquidados com CCP (tabela `OTCInventoryCCP`). Uma página por pregão.
- **[Crédito de proventos](securities_earnings.md)** — `BdiSecuritiesEarningsReader`: os proventos
  creditados no pregão, por emissor e tipo (tabela `ProventionCreditVariable`).
- **[Derivativos de balcão, estoque sem CCP](otc_inventory_wccp.md)** — `BdiOtcInventoryWccpReader`: o estoque de derivativos de balcão sem CCP (tabela `OTCInventoryWCCP`). Uma página por pregão.
- **[Derivativos de balcão, registro com CCP](otc_registration_ccp.md)** — `BdiOtcRegistrationCcpReader`: o registro diário de derivativos de balcão com CCP (tabela `OTCRegistrationCCP`). Uma página por pregão.
- **[Swap](swap_flex.md)** — `BdiSwapFlexReader`: os negócios de swap de renda fixa do pregão, por
  vencimento (tabela `SwapFlex`).
- **[Derivativos de balcão, registro sem CCP](otc_registration_wccp.md)** — `BdiOtcRegistrationWccpReader`: o registro diário de derivativos de balcão sem CCP (tabela `OTCRegistrationWCCP`). Uma página por pregão.
- **[Estatísticas de safra, café Arábica 4/5](derivatives_crop_statistics_coffee_45.md)** —
  `BdiDerivativesCropStatisticsCoffee45Reader`: os lotes de café certificados aprovados, por safra
  (tabela `HarvestCoffeApprov`). Uma página, oito colunas; layout inferido do _payload_ ao vivo.
- **[Registro de renda fixa](register.md)** — `BdiRegisterReader`: o registro de instrumentos de renda fixa de balcão (tabela `Register`). Uma página por pregão.
- **[Locais de formação de lotes, café Conilon](derivatives_production_batch_formation_conilon_coffee.md)** —
  `BdiDerivativesProductionBatchFormationConilonCoffeeReader`: os locais onde os lotes de café
  Conilon são formados (tabela `CNLDistrionCoffeLocation`). Uma página, oito colunas; layout
  inferido do _payload_ ao vivo.
- **[Indicadores econômicos](economic_indicators.md)** — `BdiEconomicIndicatorsReader`: os
  indicadores de mercado que a B3 usa para precificar contratos futuros e de opções (tabela
  `EconomicIndicators`). Uma página por pregão, uma linha por ativo e indicador.
- **[Locais de formação de lotes, café 4/5](derivatives_production_batch_formation_45_coffee.md)** —
  `BdiDerivativesProductionBatchFormation45CoffeeReader`: os locais onde os lotes de café tipo 4/5
  são formados (tabela `DistrionCoffeLocation`). Uma página, oito colunas; layout inferido do
  _payload_ ao vivo.
- **[Opções flexíveis](flexible_options.md)** — `BdiFlexibleOptionsReader`: negócios, volume em R$,
  prêmio médio e preço de exercício médio de cada série de opção flexível de balcão (tabela
  `FlexibleOptions`). Cerca de 800 a 1 200 linhas por pregão, em duas páginas quando passa de mil.
  **Layout inferido da resposta real**: a B3 não publica documento de colunas para esta tabela.
- **[Estatísticas de safra, café Conilon](derivatives_crop_statistics_coffee_conilon.md)** —
  `BdiDerivativesCropStatisticsCoffeeConilonReader`: os lotes de café Conilon certificados aprovados, por safra
  (tabela `CNLHarvestCoffeApprov`). Uma página, oito colunas; layout inferido do _payload_ ao vivo.
- **[Termo eletrônico](eletronic_term.md)** — `BdiEletronicTermReader`: o número de negócios e o
  volume em R$ e US$ do termo eletrônico de câmbio, por vencimento (tabela `EletronicTerm`). Zero
  a cinco linhas por pregão. **Layout inferido da resposta real**: a B3 não publica documento de
  colunas para esta tabela.
- **[Lotes válidos para liquidação, café Conilon](cnl_valid_lots_settle.md)** —
  `BdiCnlValidLotsSettleReader`: os lotes de café Conilon aptos a liquidar um contrato futuro
  (tabela `CNLValidLotsSettle`). Uma linha por vencimento e faixa de deságio, em geral uma só por
  pregão. **Layout inferido da resposta real**: a B3 não publica documento para esta tabela.
- **[Lotes válidos para liquidação, café Arábica](derivatives_valid_lots_settlement_arabica_coffee_contracts.md)** —
  `BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader`: os lotes de café Arábica aptos
  a liquidar um contrato futuro (tabela `ValidLotsSettle`). Uma linha por vencimento e faixa de
  deságio, de seis a oito por pregão. Layout inferido do payload ao vivo: a B3 não publica
  documento para esta tabela.
- **[Taxas DI over](di_over.md)** — `BdiDiOverReader`: a taxa do depósito interfinanceiro de um
  dia (tabela `DIover`). Uma linha por pregão, com número de operações, volume financeiro, taxa
  média, fator diário e taxa SELIC.
- **[Mercado à vista, maiores altas](equities_greatest_upsides.md)** —
  `BdiEquitiesGreatestUpsidesReader`: as maiores altas do pregão no mercado à vista, com preço e
  oscilação (tabela `InCashMarketBiggestHighs`). Uma página, sem coluna de data; layout inferido do
  _payload_ ao vivo.
- **[Histórico de taxas de câmbio (Res. BCB nº 120)](historical_exchange.md)** —
  `BdiHistoricalExchangeReader`: as taxas de câmbio oficiais determinadas pelo Banco Central
  (tabela `HistoricalExchange`), que a B3 usa para precificar contratos futuros e de opções
  referenciados em moeda. **Histórico de cinco anos completos mais o ano corrente**, ao contrário
  dos demais datasets da seção. O _reader_ desfaz uma troca de nomes da API, publicando o ativo em
  `ASST` e o instrumento em `TCKR_SYMB` como manda o glossário.
- **[Ações do IBOVESPA, maiores altas](indexes_ibov_greatest_upsides.md)** —
  `BdiIndexesIbovGreatestUpsidesReader`: as maiores altas entre as ações do IBOVESPA, com preço e
  oscilação (pode trazer oscilações negativas) (tabela `IbovespaStockBiggestHighs`). Uma página,
  sem coluna de data; layout inferido do _payload_ ao vivo.
- **[Ações do IBOVESPA, maiores baixas](indexes_ibov_greatest_downsides.md)** —
  `BdiIndexesIbovGreatestDownsidesReader`: as maiores baixas entre as ações do IBOVESPA, com preço
  e oscilação (tabela `IbovespaStockBiggestLow`). Uma página, sem coluna de data; layout inferido
  do _payload_ ao vivo.
- **[Estoque de renda fixa](stock.md)** — `BdiStockReader`: o volume em estoque dos instrumentos de
  renda fixa de balcão registrados na B3 (tabela `Stock`). Uma linha por tipo de instrumento, com
  quantidades, volumes e número de instrumentos.
- **[Composição das carteiras de índices](indexes_composition_portfolios_preview.md)** —
  `BdiIndexesCompositionPortfoliosPreviewReader`: os ativos de todas as carteiras de índices, com
  quantidade teórica e participação (tabela `PreviaQuadrimestral`). Uma linha por índice e ativo.
  **Layout inferido da resposta real**: a B3 não publica documento de colunas para esta tabela.
- **[Prévia das carteiras de índices](previa.md)** — `BdiPreviaReader`: os ativos das prévias das
  novas carteiras dos índices (tabela `Previa`). Uma linha por prévia, índice e ativo.
  **Layout inferido da resposta real**: a B3 não publica documento de colunas para esta tabela.
- **[Evolução dos índices](indexes_closing_evolution.md)** — `BdiIndexesDayBehaviorReader`,
  `BdiIndexesSharesBehaviorReader` e `BdiIndexesClosingEvolutionReader`: preços do pregão,
  comportamento das ações e variação de cada índice (tabela `INDEXES`). Uma linha por índice.
  **Layout inferido da resposta real**: a B3 não publica documento de colunas para esta tabela.
- **[Liquidação de renda fixa](sale_off.md)** — `BdiSaleOffReader`: a quantidade e o volume
  liquidados por tipo de instrumento, operação e modalidade (tabela `SaleOff`).
- **[Participação dos investidores](shares_inves_volum.md)** — `BdiSharesInvesVolumReader`: a
  participação de cada tipo de investidor no volume, acumulada no mês (tabela `SharesInvesVolum`).
  Uma página; layout inferido do _payload_ ao vivo.
- **[Participação dos investidores mensal](shares_inves_volum_monthly.md)** —
  `BdiSharesInvesVolumMonthlyReader`: a participação de cada tipo de investidor por mercado no mês
  informado pela B3 (tabela `SharesInvesVolumMonthly`). Uma página; layout inferido do _payload_ ao vivo.
- **[TDA, valores nominais](tda.md)** — `BdiTdaReader`: o valor nominal de cada tipo de TDA
  (tabela `TDA`). Publicada **uma vez por mês**, no quinto dia útil.
- **[Valores de referência de ETFs](indexes_ochl.md)** — `BdiIndexesOchlReader`: os valores de
  referência (IOPV) das cotas dos ETFs no pregão (tabela `IOPV`).
- **[Negócios de renda fixa no Puma](debentures_business.md)** — `BdiDebenturesBusinessReader`:
  preços, ofertas, quantidade e volume por instrumento (tabela `DebenturesBusiness`).
- **[Custódia fungível](securities_fungible_custody.md)** — `BdiSecuritiesFungibleCustodyReader`:
  os prazos de subscrição e cessão de direitos de ativos em custódia fungível (tabela
  `FugibleCustody`).
- **[Resumo das operações de derivativos](derivatives_summary_trades.md)** —
  `BdiDerivativesSummaryTradesReader`: o resumo do pregão de derivativos por linha de contrato, com
  subtotais e totais (tabela `DerivativesOperation2`). Uma página, dez colunas; layout inferido do
  _payload_ ao vivo.
- **[Resumo das operações de ações](operations_summary.md)** — `BdiOperationsSummaryReader`: o
  resumo das operações do mercado de ações, por tipo de negociação e por índice (tabela
  `StocksOperationSummary`).
- **[Negócio a negócio de renda fixa](trade.md)** — `BdiTradeReader`: cada negócio de balcão
  registrado (tabela `Trade`). **Paginado e pesado**: cerca de 32 mil linhas por pregão.
- **[Volume médio mensal de ações](stocks_monthly_volumes.md)** — `BdiStocksMonthlyVolumesReader`:
  o volume médio diário negociado em ações, mês a mês, em R$ milhões (tabela `AverageChart`).
- **[Posições em aberto](open_positions_equities.md)** — `BdiOpenPositionsEquitiesReader`: as
  posições em aberto de futuros e opções (tabela `OpenPositionsEquities`). **Paginado e
  pesado**: cerca de 39 mil linhas por pregão; a API não envia data, e o _reader_ carimba `RPT_DT`.
- **[Mercado a termo de ações](stocks_forwards.md)** — `BdiStocksForwardsReader`: as operações do
  mercado a termo de ações, por ativo e prazo (tabela `ForwardMarket`).
- **[Cadastro de instrumentos (Balcão)](instrument_registration.md)** —
  `BdiInstrumentRegistrationReader`: o cadastro dos instrumentos de renda fixa de balcão (tabela
  `InstrumentRegistration`). **Paginado de verdade e pesado**: cerca de 270 mil linhas por pregão, e
  cada página repete a lista de _tickers_ da sessão inteira.
- **[Negócio a negócio de derivativos](tick_by_tick_derivatives.md)** —
  `BdiTickByTickDerivativesReader`: todos os negócios do pregão em derivativos de bolsa, lidos do
  arquivo do `drp.b3.com.br` em blocos. **Pesado**: milhões de linhas por pregão.
- **[Cadastro de instrumentos (derivativos)](instruments_derivatives.md)** —
  `BdiInstrumentsDerivativesReader`: o cadastro dos instrumentos derivativos de bolsa (tabela
  `InstrumentsDerivatives`), uma linha por instrumento e pregão. **Paginado de verdade**: cerca de
  9 500 linhas por pregão. **Contrato de coluna completa** (as 39 colunas da fonte, em ordem).
- **[Cadastro de instrumentos (ações)](instruments_equities.md)** —
  `BdiInstrumentsEquitiesReader`: o cadastro dos instrumentos de ações e afins (tabela
  `InstrumentsEquities`), uma linha por instrumento e pregão. **Paginado de verdade e pesado**:
  cerca de 72 mil linhas por pregão, em 72 páginas. **Contrato de coluna completa** (as 31 colunas
  da fonte, em ordem).
- **[Negociações compromissadas de debêntures](repodebenture.md)** — `BdiRepodebentureReader`: as
  operações compromissadas com debêntures registradas na B3 (tabela `Repodebenture`), uma linha por
  instrumento e data de compromisso. **Paginado de verdade**: lê até a primeira página vazia.
- **[Ações mais negociadas à vista](stocks_most_traded.md)** — `BdiStocksMostTradedReader`: os
  ativos de maior volume no mercado à vista, com volume em R$ mil e participação (tabela `InCash`).
  Uma página, sem coluna de data; layout inferido do _payload_ ao vivo.
- **[Negociações compromissadas](repurchase_dealings.md)** — `BdiRepurchaseDealingsReader`: as
  negociações compromissadas de renda fixa registradas na NoMe (tabela `RepurchaseDealings`). Uma
  linha por data e tipo de instrumento, com prazo médio, financeiro médio, número de negociações e
  volume financeiro. **Contrato de coluna completa** (as 6 colunas da fonte, em ordem).
- **[Mercado à vista, maiores baixas](equities_greatest_downsides.md)** —
  `BdiEquitiesGreatestDownsidesReader`: as dez maiores baixas do pregão no mercado à vista, com
  preço e oscilação (tabela `InCashMarketBiggestLow`). Uma página, quatro colunas; layout inferido
  do _payload_ ao vivo.
- **[Negócios consolidados do pregão](consolidated_trades.md)** — `BdiConsolidatedTradesReader`: o
  `TradeInformationConsolidatedFile`, uma linha por instrumento com preços, quantidade de negócios
  e volume financeiro do dia. Vem de `arquivos.b3.com.br/api/download` (pedido do nome e da data,
  depois _download_ por _token_) e não da API de tabelas do BDI; o arquivo é um CSV com uma linha de
  status antes do cabeçalho. O _download_ vive numa base privada que o arquivo do
  _after-market_ também usa.
- **[Negócio a negócio de renda variável](tick_by_tick_variable_income.md)** —
  `BdiTickByTickVariableIncomeReader`: todos os negócios do pregão em renda variável, lidos do
  arquivo do `drp.b3.com.br` em blocos. **Pesado**: milhões de linhas por pregão; o arquivo da B3
  já veio incompleto (23/12/2026).
- **[Negócios consolidados do after-market](consolidated_trades_after_mkt.md)** —
  `BdiConsolidatedTradesAfterMktReader`: o `TradeInformationConsolidatedAfterHoursFile`, com o mesmo
  layout de 15 colunas do arquivo do pregão regular e o mesmo _download_ por _token_ (base privada
  compartilhada), uma linha por instrumento do arquivo do _after-market_ (inclusive os sem negócio).
- **[Opções de venda mais negociadas](derivatives_puts_most_traded.md)** —
  `BdiDerivativesPutsMostTradedReader`: o ranking das opções de venda de maior volume no pregão
  (tabela `OptionsSelling`). Uma página, cinco colunas; layout inferido do _payload_ ao vivo.
- **[Resumo diário do mercado à vista de ações](stocks_summary.md)** — `BdiStocksSummaryReader`: o
  resumo por pregão do mercado à vista (tabela `DailyAverageStocks`). Uma linha por instrumento com a
  quantidade de negócios e o volume financeiro negociado do dia.
- **[Opções de compra mais negociadas](derivatives_calls_most_traded.md)** —
  `BdiDerivativesCallsMostTradedReader`: o ranking das opções de compra de maior volume no pregão
  (tabela `OptionsPurshase`). Uma página, cinco colunas; layout inferido do _payload_ ao vivo.
- **[Resumo de derivativos](derivatives_summary_volume.md)** —
  `BdiDerivativesSummaryVolumeReader`: os contratos de derivativos negociados no pregão e as médias
  diárias do mês, trimestre, semestre e ano, com e sem minis (tabela `DailyAverageDerivatives2`).
  Uma página, nove linhas; layout inferido do _payload_ ao vivo.

Cada padrão ganha a sua própria página, com **Descrição** e **Exemplos**. Ao migrar um novo dataset
BDI (#5–#42), acrescente uma página nesta pasta e registre-a no `nav:` do `mkdocs.yml` no mesmo
commit.

---

## Forma de um leitor

Todo _reader_ desta seção tem a mesma forma — construído sobre a base `_base_bdi_reader` (privada):

```python
Reader(date_ref: datetime.date, path_raw: pathlib.Path | None = None) -> Reader
Reader.read() -> pandas.DataFrame
```

| Parâmetro | Tipo | Significado |
|-----------|------|-------------|
| `date_ref` | `datetime.date` | Pregão a ler. **Obrigatório, sem padrão** — o endpoint do BDI é endereçado por data, então não existe um "mais recente". Precisa do dia útil anterior? Calcule-o e passe explicitamente. |
| `path_raw` | `pathlib.Path`, opcional | Diretório onde **manter** cada página JSON bruta baixada (a camada _bronze_ de um _datalake_). `None` (padrão) usa um diretório temporário removido ao final. |

`read()` retorna um `DataFrame` cujas colunas são as da própria fonte, em _UPPER_SNAKE_CASE_
(`TckrSymb` → `TCKR_SYMB`), tipadas explicitamente — nunca a inferência do pandas.

---

## Colunas de proveniência

Todo `DataFrame` devolvido carrega, **ao lado** das colunas de origem, seis colunas de
**proveniência**, para que a camada _bronze_ de um _datalake_ seja autodescritiva e rastreável:

| Coluna | Conteúdo |
|--------|----------|
| `url` | URL exata de onde o dado foi baixado. |
| `updated_at` | _Timestamp_ de coleta (quando esta leitura buscou o dado), **UTC, tz-aware**. |
| `source_key` | Identificador do dataset (do contrato) — distingue _readers_ que compartilham a mesma `url`. |
| `package_version` | Versão do pacote que produziu a linha (para re-ingestão após correção de bug). |
| `ingestion_run_id` | UUID gerado uma vez por `read()`, comum a todas as linhas daquela leitura. |
| `content_hash` | `sha256` dos bytes do artefato baixado — detecta se a fonte mudou desde a última coleta. |

A proveniência é anexada **depois** da validação de contrato — ela não faz parte do artefato de
origem, então não precisa satisfazer o contrato da fonte. `updated_at` permanece _tz-aware_: um
destino SQL que precise de _naive_ normaliza no carregamento do _warehouse_, nunca aqui.

---

## Artefato bruto — `path_raw`

- **`None` (padrão)** — cada página é baixada num diretório temporário, lida e **descartada** na
  saída. Nada persiste; a leitura devolve apenas o `DataFrame`.
- **Um caminho** — cada página JSON **bruta e intacta** é gravada ali e **mantida**, _antes_ de
  qualquer parsing. O diretório é criado junto com os pais.

Os nomes dos arquivos:

| Leitura | Nome |
|---------|------|
| Tabela do BDI | `<source_key>_<AAAA-MM-DD>_page_0001.json`, uma por página |
| Arquivo de negócios consolidados | `<source_key>_<AAAA-MM-DD>_request.json`, o CSV com o nome da B3 e a data (`..._AAAAMMDD.csv`) e a cópia `..._table.csv` |
| Negócio a negócio | `<source_key>_<AAAA-MM-DD>.zip` |

Tabelas e pregões diferentes podem ficar no mesmo diretório. Uma nova leitura da mesma tabela e do
mesmo pregão substitui os arquivos. Se ela tiver menos páginas, as páginas antigas que sobram
ficam no diretório.

Guardar o artefato bruto é o que torna a camada _bronze_ autoritativa: quando a B3 muda o contrato
dos dados e a transformação quebra, os **bytes exatos** que causaram a falha continuam reproduzíveis
em disco, em vez de perdidos num novo _download_ de uma fonte já alterada.

---

## Validação por contrato

Cada _reader_ declara um `FileContract` (privado, em `_internal/config/contracts/daily_bulletin/`)
que fixa as colunas obrigatórias. Uma fonte que viola o contrato levanta `ContractError` — uma
coluna obrigatória ausente falha de forma **barulhenta**, em vez de silenciosa. Uma coluna nova da B3
não gera erro e chega ao `DataFrame`. Num pregão sem linhas, o cabeçalho da resposta não é conferido: o
`DataFrame` vazio traz só as colunas do contrato. Colunas monetárias
são `decimal.Decimal` exato, nunca `float` binário.
