# **Pesquisa por Pregão**

A seção `opendata_b3.search_trading_session` lê os arquivos por pregão da B3, baixados de
`www.b3.com.br/pesquisapregao/download?filelist=…`. Cada dataset é um **arquivo** (em geral um ZIP,
às vezes contendo XML ou vários membros tabulares); um _reader_ transforma um pregão em um
`pandas.DataFrame` tipado, validado por contrato e com proveniência.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Tarifação (BVBG.044, 043 e 024)](fee_files.md)** — `FeeDailyUnitCostReader`,
  `FeeUnitCostReader` e `VariableFeesReader`: custo unitário diário, custo unitário e informações
  variáveis de tarifação (`DI`, `UN`, `VA`).
- **[Tarifas públicas de renda variável (BVBG.072)](equities_fee_public_information.md)** —
  `EquitiesFeePublicInformationReader`: lê o `TX{aammdd}.zip`, mensal.
- **[Índices, IOPV e BDR (BVBG.087.01)](index_report.md)** — `IndexReportReader`: lê o
  `IR{aammdd}.zip` do pregão e devolve, numa só tabela, os índices, o IOPV dos ETFs e o preço de
  referência dos BDRs; a coluna `BLK_NM` diz o bloco de cada linha.
- **[Arquivo de instrumentos (BVBG.028.02)](instruments_file.md)** — `InstrumentsFileReader`: lê o
  `IN{aammdd}.zip` do pregão (um zip dentro de um zip, com um XML ISO-20022 `InstrumentReport` por
  _snapshot_ intradiário) e devolve uma linha por instrumento registrado — ações, futuros, opções, ouro, estratégias e renda fixa — achatando os
  blocos específicos de cada tipo num único _frame_. Inaugura esta seção e é a base da família de 18
  variantes de instrumentos.
- **Instrumentos por tipo** — dezessete _readers_ que leem o **mesmo** `IN{aammdd}.zip` e projetam
  **um** bloco `InstrmInf` cada, com a lista **completa** de campos que a B3 declara para aquele
  tipo:
  [Ações](instruments_file_eqty.md) · [Opções sobre ações](instruments_file_optn_on_eqts.md) ·
  [Opções sobre disponível e futuros](instruments_file_optn_on_spot_and_futures.md) ·
  [Exercício de opções sobre ações](instruments_file_exrc_eqts.md) ·
  [Termo de ações](instruments_file_eqty_fwd.md) · [Renda fixa](instruments_file_fxd_incm.md) ·
  [ADRs](instruments_file_adr.md) · [BTC](instruments_file_btc.md) ·
  [Contratos futuros](instruments_file_futr_ctrcts.md) ·
  [Exercício de opções sobre derivativos](instruments_file_drvs_optn_exrc.md) ·
  [Estratégias](instruments_file_strtgy.md) ·
  [Títulos públicos nacionais](instruments_file_ntl_bd.md) ·
  [Títulos internacionais](instruments_file_intl_bd.md) ·
  [Renda fixa não negociável](instruments_file_fxd_incm_non_trdbl.md) ·
  [Balcão (OTC)](instruments_file_otc.md) · [Disponível (cash)](instruments_file_csh.md) ·
  [Fundos de investimento (FIC)](instruments_file_fic.md).
- **[Derivativos — fatores de ponderação](derivatives_market_consideration_factors.md)** —
  `DerivativesMarketConsiderationFactorsReader`: lê o `GL{aammdd}.zip` (`GTSLine.txt`), de largura
  fixa. **A B3 não atualiza mais este arquivo** (último pregão com dados: 05/02/2026).
- **[Derivativos — swap cambial (mark to market)](derivatives_market_dollar_swap.md)** —
  `DerivativesMarketDollarSwapReader`: lê o `MM{aammdd}.ex_`, de largura fixa, com a marcação a
  mercado de cada série do swap cambial.
- **[Derivativos — indicadores econômicos e agropecuários](derivatives_market_economic_agricultural_indicators.md)** —
  `DerivativesMarketEconomicAgriculturalIndicatorsReader`: lê o `ID{aammdd}.ex_`, de largura fixa, com os indicadores do pregão e a escala decimal de cada registro.
- **[Ações — prêmio de referência de opções](equities_option_reference_premiums.md)** —
  `EquitiesOptionReferencePremiumsReader`: lê o `PE{aammdd}.ex_` com o prêmio teórico de cada
  opção de ação ou BDR autorizada à negociação.
- **[Derivativos — prêmio de referência de opções](derivatives_market_option_reference_premium.md)** —
  `DerivativesMarketOptionReferencePremiumReader`: lê o `RE{aammdd}.ex_`, de largura fixa (layout
  `Premio.xls`), com o prêmio de referência de cada opção de derivativos.
- **[Derivativos — taxas de mercado para swaps](derivatives_market_swap_market_rates.md)** —
  `DerivativesMarketSwapMarketRatesReader`: lê o `TS{aammdd}.ex_`, de largura fixa, com as taxas
  teóricas dos vértices das curvas de swap.
- **[Renda fixa — preços e taxas](fixed_income.md)** —
  `FixedIncomeReader`: lê o `RF{aammdd}.ex_` com preço unitário e taxas por ativo de renda fixa
  (colunas inferidas, sem layout publicado pela B3).
- **[Metadados de layout (BVBG.028 UP2DATA)](instruments_layout_meta.md)** —
  `InstrumentsLayoutMetaReader`: baixa a planilha autoritativa de layout da B3 e devolve um _snapshot_
  tipado dos campos declarados (para o _datalake_ e para o job semanal de deriva de contrato).
- **[Câmbio — taxas praticadas e volume líquido](fx_market.md)** — `FxMarketTradedRatesReader`
  e `FxMarketNetSettledVolumeReader`: leem o `CT{aammdd}` e o `CV{aammdd}`.
- **[Lista de instrumentos negociáveis](tradable_security_list.md)** —
  `TradableSecurityListReader`: lê o CSV do `SecurityList{aammdd}.zip`.
- **[Preços do pregão (BVBG.086.01)](price_report.md)** — `PriceReportReader`: lê o `PR{aammdd}.zip`,
  um XML ISO-20022 com o resumo de negociação de cada instrumento no dia.
- **[Cenários de margem para ativos líquidos](derivatives_market_margin_scenarios.md)** —
  `DerivativesMarketMarginScenariosReader`: lê o `CN{aammdd}.zip`, um `.txt` sem cabeçalho de colunas.
- **[Instrumentos indicadores (BVBG.029.02)](instruments_file_indicators.md)** —
  `InstrumentsFileIndicatorsReader`: lê o `II{aammdd}.zip`, um XML ISO-20022.
- **[Margem teórica máxima](maximum_theoretical_margin.md)** — `MaximumTheoreticalMarginReader`: lê o
  `MT{aammdd}.zip`, um CSV com registros `INSTRUMENT` e `MTM`.
- **[Fatores primitivos de risco](primitive_risk_factors.md)** — `PrimitiveRiskFactorsReader`: lê o
  `FP{aammdd}.zip`, um `.txt` sem cabeçalho de colunas.
- **[Parâmetros de grupos de instrumentos](instrument_group_parameters.md)** — `InstrumentGroupParametersReader`: lê o `PG{aammdd}.zip`, os parâmetros de cada grupo de instrumentos (mercado, prazos, intervalo de vencimento).
- **[Grupos de instrumentos OTC](mapping_otc_instrument_groups.md)** — `MappingOtcInstrumentGroupsReader`: lê o `MO{aammdd}.zip`, o mapeamento de grupos de instrumentos de balcão para ativo-objeto, fórmula de risco e FPR.
- **[Fórmulas de risco](risk_formulas.md)** — `RiskFormulasReader`: lê o `FR{aammdd}.zip`, a lista de fórmulas de risco.
- **[Agrupamento de instrumentos padronizados](standardized_instrument_groups.md)** — `StandardizedInstrumentGroupsReader`: lê o `AI{aammdd}.zip`, a ligação de cada instrumento ao seu grupo.
- **[Cenários de superfície](surface_scenarios.md)** — `SurfaceScenariosReader`: lê, por _byte range_,
  só os fatores pedidos do `CenariosTipoSuperficie{aammdd}.zip` (24 GB).
- **[Cenários de curva](curve_scenarios.md)** — `CurveScenariosReader`: lê, por _byte range_, os
  vértices dos fatores pedidos do `CenariosTipoCurva{aammdd}.zip`.
- **[Cenários spot](spot_scenarios.md)** — `SpotScenariosReader`: lê, por _byte range_, os fatores
  pedidos do `CenariosTipoSpot{aammdd}.zip`.
- **[Títulos públicos — preços referenciais](securities_market_government_securities_prices.md)** —
  `SecuritiesMarketGovernmentSecuritiesPricesReader`: lê o `PU{aammdd}.ex_`, com o PU de mercado, em
  cenário de estresse e para D+1 de cada título público.
- **[Limites diários de liquidez](daily_liquidity_limits.md)** — `DailyLiquidityLimitsReader`: lê o
  `LD{aammdd}.zip`, um `.txt` sem cabeçalho cujas linhas terminam em `;`.
- **[Outros limites diários de liquidez](other_daily_liquidity_limits.md)** —
  `OtherDailyLiquidityLimitsReader`: lê o `LA{aammdd}.zip`, um `.txt` sem cabeçalho de seis campos
  e sem `;` terminador (o layout da B3 documenta cinco).
- **[Grupos de instrumentos padronizados](mapping_standardized_instrument_groups.md)** —
  `MappingStandardizedInstrumentGroupsReader`: lê o `MP{aammdd}.zip`, o mapeamento de grupos de
  instrumentos para fórmulas de risco e FPR (com duas colunas `INFERIDO_*` fora do layout da B3).

Cada padrão ganha a sua própria página, com **Descrição** e **Exemplos**. Ao migrar um novo dataset
desta seção, acrescente uma página nesta pasta e registre-a no `nav:` do `mkdocs.yml` no mesmo
commit.

---

## Duas formas de _reader_ nesta seção

A maioria dos datasets desta seção são downloads **tabulares** (CSV/ZIP) e compartilham a base
_Template-Method_ `_base_pregao_reader` (download → localizar membro → ler → carimbar). Uma fonte
que **não** cabe nessa forma — a família `instruments_file`, que é **XML aninhado** — usa a base
`_base_instruments_file_reader`, que implementa o _port_ `IngestionReader` diretamente,
reaproveitando os mesmos _seams_ internos (download com _retry_, retenção do artefato bruto,
proveniência), mas achatando o XML pelo _seam_ `xml_reader` em vez de ler uma tabela.

### Um download, dezoito _readers_

O `IN{aammdd}.zip` traz XML em que cada registro `<Instrm>` aninha os seus campos
específicos sob **exatamente um** de 20 blocos `<InstrmInf>`. Daí duas formas de ler o mesmo
arquivo:

| Quero… | _Reader_ | Resultado |
|--------|----------|-----------|
| todos os tipos, layout publicado pela B3 | `InstrumentsFileReader` | 52 colunas, uma linha por instrumento de **qualquer** tipo |
| um tipo, com todos os campos dele | `InstrumentsFile<Tipo>Reader` | só os registros daquele bloco, com a lista **completa** de campos do tipo |

Os _readers_ por tipo herdam ainda as colunas de nível de registro comuns a todo instrumento
(data de referência, identificação e atributos comuns), que vivem **fora** do bloco — é o que
mantém os _frames_ por tipo comparáveis entre si.

#### Qual XML de dentro do arquivo

O download é um `.zip` cujo único membro é **outro** `.zip`, e é esse que traz os XML — **um por
_snapshot_ intradiário** que a B3 publicou para o pregão (nos arquivos conferidos, um de
pré-abertura e um de pós-fechamento). Os _snapshots_ são **cumulativos**: no `IN260729` o mais
recente trazia os 183.164 instrumentos do primeiro **mais 10**, sem remover nenhum.

Por isso todo _reader_ da família lê o _snapshot_ de **maior `CreDtAndTm`** — o cabeçalho
`BizFileHdr` de cada XML declara quando ele foi gerado. Ler qualquer outro descartaria em
silêncio os registros tardios do pregão. Um _snapshot_ sem `CreDtAndTm` faz o _reader_ falhar
alto, em vez de adivinhar qual é o vigente.

#### Download incompleto não passa por pregão pequeno

O mesmo cabeçalho declara **quantos registros** o _snapshot_ carrega (`TtlNbOfMsg` — em
ISO-20022 cada `<Instrm>` é uma _message_). Todo _reader_ da família confere esse número contra
os registros efetivamente lidos e **falha alto** quando eles divergem.

A conferência existe porque um download interrompido é invisível por construção: o XML é
bem-formado até onde chegou, cada linha que chegou é válida, o contrato e a tipagem passam — e o
_frame_ volta menor, indistinguível de uma sessão com menos instrumentos. A contagem é feita
**antes** do filtro de sub-bloco, então vale igual para o _reader_ consolidado e para os
dezessete por tipo, cujas linhas são um recorte do arquivo.

Todo _reader_ tem a mesma forma pública:

```python
Reader(date_ref: datetime.date, path_raw: pathlib.Path | None = None) -> Reader
Reader.read() -> pandas.DataFrame
```

| Parâmetro | Tipo | Significado |
|-----------|------|-------------|
| `date_ref` | `datetime.date` | Pregão a ler. **Obrigatório** — o endpoint é endereçado por data. |
| `path_raw` | `pathlib.Path`, opcional | Diretório onde **manter** o artefato bruto baixado (camada _bronze_ do _datalake_). `None` (padrão) usa um diretório temporário removido ao final. |

#### Memória

O XML é lido em **_stream_**: cada registro é projetado e liberado em seguida, então o pico de
memória acompanha as **linhas mantidas**, não o tamanho do arquivo. Medido contra um `IN260729`
real (660 MB, 183.164 registros):

| Leitura | Pico |
|---|---:|
| um bloco pequeno (ex.: `FICInf`, 2 linhas) | ~1,13 GB |
| `InstrumentsFileReader` (todos os 183.164 registros) | ~1,86 GB |

Até a 0.3.0 a árvore inteira era materializada e **qualquer** leitura custava ~3,0–3,6 GB — uma
projeção de duas linhas pagava o arquivo todo. Ainda assim, contar com ~2 GB disponíveis é o
mínimo razoável para ler este arquivo.

---

## Colunas de proveniência

Todo `DataFrame` devolvido carrega, **ao lado** das colunas de origem, seis colunas de
**proveniência** — `url`, `updated_at` (UTC, tz-aware), `source_key`, `package_version`,
`ingestion_run_id`, `content_hash` — anexadas **depois** da validação de contrato, para que a camada
_bronze_ seja autodescritiva e rastreável.

---

## Artefato bruto — `path_raw`

- **`None` (padrão)** — o artefato é baixado num diretório temporário, lido e **descartado**.
- **Um caminho** — o artefato **bruto e intacto** (`.zip`) é gravado ali e **mantido**, _antes_ de
  qualquer _parsing_ — os bytes exatos que uma quebra de contrato produziria ficam reproduzíveis.

O nome é `download_` seguido do nome do arquivo na B3, que traz o código e a data
(`download_IN261223.zip`, `download_RE261223.ex_`). Arquivos e pregões diferentes podem ficar no
mesmo diretório. Uma nova leitura do mesmo arquivo e do mesmo pregão o substitui. _Readers_ que
leem o mesmo arquivo da B3 baixam cada um o seu; só o nome do arquivo é o mesmo.

---

## Validação por contrato

Cada _reader_ declara um `FileContract` (privado, em
`_internal/config/contracts/search_trading_session/`) que fixa as colunas obrigatórias. Uma fonte
que viola o contrato levanta `ContractError`. Colunas monetárias e quantidades são `decimal.Decimal`
exato, nunca `float` binário.
