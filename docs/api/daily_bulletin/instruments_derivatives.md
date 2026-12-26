---
nav: Cadastro de instrumentos (derivativos)
nav_order: 28
readme_order: 30
readme: |
  [`BdiInstrumentsDerivativesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/instruments_derivatives/) — o cadastro dos instrumentos derivativos de bolsa (`InstrumentsDerivatives`).
---

# **Cadastro de instrumentos (derivativos) — BDI**

Leitura do cadastro dos instrumentos derivativos de bolsa (tabela `InstrumentsDerivatives` da B3),
publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiInstrumentsDerivativesReader` baixa a tabela de um pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com
**uma linha por instrumento**: futuros, opções, estratégias, termo e swap cambial, com ativo,
mercado, vencimento, janela de negociação, ISIN, código CFI, multiplicador do contrato e, nas
opções, o preço e o estilo de exercício.

É um **contrato de coluna completa**: as 39 colunas da fonte são fixadas em ordem
(`bool_full_column=True`), então uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não interrompe a leitura (segue no `DataFrame`). Hoje nenhum job aponta
essa coluna nova: o job semanal de _drift_ de contratos compara só o layout BVBG.028 do arquivo de
instrumentos, não as tabelas do BDI. O layout é o glossário oficial _Cadastro de Instrumentos (Listados)_
(`Glossario InstrumentsConsolidatedFile 2024.pdf`, versão de 02/02/2024), conferido contra
respostas **ao vivo** de 18/11 a 09/12/2026. O glossário descreve os 52 campos do arquivo inteiro de
instrumentos listados; a tabela serve **39** deles, na mesma ordem do glossário, e todos os 39 estão
definidos nele, de modo que nenhuma coluna precisou de nome `INFERIDO_`. Os 13 campos que a tabela
não serve (`PureGoldWght`, `DstrbtnId`, `PricFctr`, `DaysToSttlm`, `SrsTpNm`, `PrtcnFlg`,
`AutomtcExrcInd`, `SpcfctnCd`, `CrpnNm`, `CorpActnStartDt`, `CtdyTrtmntTpNm`, `MktCptlstn` e
`CorpGovnLvlNm`) estão **ausentes do payload ao vivo** de `InstrumentsDerivatives` (cabeçalho de 39
campos, medido em 09/12/2026); o glossário os lista para o arquivo consolidado inteiro, e `SrsTpNm`,
`PrtcnFlg` e `AutomtcExrcInd` descrevem opções sobre ações. Se a B3 passar a enviá-los, o leitor
os mantém (colunas extras seguem no `DataFrame`).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data de referência: o pregão pedido. |
| `TCKR_SYMB` | `string` | Código do instrumento, único por linha. |
| `ASST` | `string` | Ativo (mercadoria) associado: `DOL`, `BGI`, `DI1`… |
| `ASST_DESC` | `string` | Descrição do ativo. |
| `SGMT_NM` | `string` | Segmento: `FINANCIAL` ou `AGRIBUSINESS`. |
| `MKT_NM` | `string` | Mercado: `FUTURE`, `OPTIONS ON FUTURE`, `OPTIONS ON SPOT` ou `FORWARD`. |
| `SCTY_CTGY_NM` | `string` | Categoria (`STOCK FUTURE`, `ROLLOVER`, `FX SWAP`, `61`…); `NA` na maioria. |
| `XPRTN_DT` | `date` | Data de vencimento. |
| `XPRTN_CD` | `string` | Código de vencimento (`F27`, `Z6F7`…). |
| `TRADG_START_DT` | `date` | Início da negociação. |
| `TRADG_END_DT` | `date` | Fim da negociação. |
| `BASE_CD` | `Int64` | Base de contagem de dias (`252`, `360`), só em contratos negociados em taxa. |
| `CONVS_CRIT_NM` | `string` | Critério de conversão de taxa em preço (`Exponential`…). |
| `MTRTY_DT_TRGT_PT` | `Decimal` | Pontos no vencimento, para converter taxa em preço. |
| `REQRD_CONVS_IND` | `string` | Indicador de conversão (`true`/`false`, como a fonte envia). |
| `ISIN` | `string` | Código ISIN, único por linha. |
| `CFICD` | `string` | Código CFI. |
| `DLVRY_NTCE_START_DT` | `date` | Início do aviso de entrega; só em entrega física. |
| `DLVRY_NTCE_END_DT` | `date` | Fim do aviso de entrega; só em entrega física. |
| `OPTN_TP` | `string` | `Call` ou `Put`; só em opções. |
| `CTRCT_MLTPLR` | `Decimal` | Multiplicador do contrato, exato (`330`, `0.00025`). |
| `ASST_QTN_QTY` | `Decimal` | Quantidade de ativos em que o preço se baseia. |
| `ALLCN_RND_LOT` | `Int64` | Tamanho do lote de alocação. |
| `TRADG_CCY` | `string` | Moeda de negociação (`BRL`, `USD`, `ZAR`…). |
| `DLVRY_TP_NM` | `string` | Tipo de entrega: `Financial` ou `Physical Delivery`. |
| `WDRWL_DAYS` | `Int64` | Dias de saque até o vencimento, inclusive. |
| `WRKG_DAYS` | `Int64` | Dias úteis até o vencimento, inclusive. |
| `CLNR_DAYS` | `Int64` | Dias corridos até o vencimento, inclusive. |
| `RLVR_BASE_PRIC_NM` | `string` | Preço-base do valor da estratégia (`Last Price`). |
| `OPNG_FUTR_POS_DAY` | `Int64` | Dias para abrir a posição futura (_forward points_). |
| `SD_TP_CD1` | `string` | Lado da perna 1 de uma estratégia: `BUYI` ou `SELL`. |
| `UNDRLYG_TCKR_SYMB1` | `string` | Instrumento da perna 1. |
| `SD_TP_CD2` | `string` | Lado da perna 2: `BUYI` ou `SELL`. |
| `UNDRLYG_TCKR_SYMB2` | `string` | Instrumento da perna 2. |
| `EXRC_PRIC` | `Decimal` | Preço de exercício, exato; só em opções. |
| `OPTN_STYLE` | `string` | Estilo da opção: `AMER` ou `EURO`. |
| `VAL_TP_NM` | `string` | Se o valor é um preço ou uma taxa: `Price` ou `Rate`. |
| `PRM_UPFRNT_IND` | `string` | Prêmio pago antecipadamente: `True` ou `true`, como a fonte envia. |
| `OPNG_POS_LMT_DT` | `date` | Data-limite de posições em aberto; só em opções. |

### Paginado de verdade

A tabela tem **uma linha por instrumento**. Em 09/12/2026 foram 9 500 linhas em 10 páginas de 1 000
(a última com 500), seguidas de uma página vazia, então `int_max_pages` é `None` e o _reader_ lê até
a página vazia, como manda a base. A resposta traz `pageCount`, que também deu 10. Em 18/11/2026 a
tabela tinha 9 445 linhas. O _ticker_ é único por linha (9 500 distintos em 9 500 linhas), e a ordem
padrão já é por _ticker_; o _reader_ pede `?sort=TckrSymb` mesmo assim, para que a fronteira entre
páginas continue estável se a B3 mudar o padrão.

A resposta declara `limitDate` `D-21`, a janela de dias que o serviço atende. Um pregão sem dados
(feriado como 20/11/2026, fim de semana como 05/12/2026) devolve um `DataFrame` vazio, com as
colunas do contrato.

A janela anda com o calendário: um pregão mais antigo que `D-21` também não é erro de código
(ver [a janela de disponibilidade](index.md)). Os exemplos abaixo usam 09/12/2026 e deixam de
devolver linhas quando essa data sair da janela; troque pela data de um pregão recente.

### Onde o glossário e a fonte diferem

Entre os 39 campos servidos e o glossário não há diferença de campos, ordem ou significado (os
campos que o payload não traz estão listados acima). Diferem só a grafia e o tipo de alguns valores, e o _reader_ publica o que a fonte envia:

- **Inteiros no lugar de decimais**: multiplicador, quantidade, pontos e preço de exercício chegam
  como inteiro (`330`) ou decimal (`0.00025`, `5.4`) na mesma coluna. Ficam `Decimal` exatos.
- **Indicadores** `REQRD_CONVS_IND` e `PRM_UPFRNT_IND` chegam como texto (`true`, `false`, `True`);
  `PRM_UPFRNT_IND` mistura `True` e `true` no mesmo pregão. É uma **irregularidade conhecida da
fonte**, mantida de propósito (não é bug do leitor): compare sem diferenciar caixa.
- **Categoria** pode ser o texto `61`: não é número, e fica `string`.
- O glossário descreve segmento e mercado com códigos e nomes em português; a fonte envia o nome em
  inglês (`FINANCIAL`, `FUTURE`).

### Colunas nulas

Nenhuma coluna é inteiramente nula em 09/12/2026 (9 500 linhas) nem em 18/11/2026 (9 445). Dentro de
um tipo de instrumento, porém, há colunas que só valem para ele — é do cadastro, não uma falha de
leitura. Abaixo, as colunas **preenchidas** em N de 9 500 linhas em 09/12/2026 (as demais linhas
são nulas): `OPTN_TP`, `EXRC_PRIC`, `OPTN_STYLE`, `PRM_UPFRNT_IND` e
`OPNG_POS_LMT_DT` em 7 700 (só opções); `SCTY_CTGY_NM` em 1 261; `BASE_CD`, `CONVS_CRIT_NM` em 184
(contratos em taxa, `REQRD_CONVS_IND` `true`); `MTRTY_DT_TRGT_PT` em 189 (os 184 mais 5 termos `SCS`
com `REQRD_CONVS_IND` `false`); `REQRD_CONVS_IND` em 193 (184 `true`, 9 `false`);
`DLVRY_NTCE_START_DT` e `DLVRY_NTCE_END_DT` em 15 (entrega física); `DLVRY_TP_NM` e `VAL_TP_NM` em
627; `RLVR_BASE_PRIC_NM` em 148; `SD_TP_CD1`/`UNDRLYG_TCKR_SYMB1` em 1 173 (as 1 171
estratégias e os 2 _forward points_ `FRP0`/`FRP1`) e `SD_TP_CD2`/`UNDRLYG_TCKR_SYMB2` em 1 096
(estratégias); `CTRCT_MLTPLR` em 8 329 (nulo nas 1 171 estratégias; os 2 _forward points_ têm
multiplicador) e `ASST_QTN_QTY` em 8 327 (nulo nessas 1 173 linhas com perna); `WDRWL_DAYS`,
`WRKG_DAYS` e `CLNR_DAYS` em 8 301 (nulos nessas 1 173 linhas e em 26 opções sobre disponível);
`OPNG_FUTR_POS_DAY` em apenas 2 (os _forward points_).
As demais colunas vêm preenchidas em todas as linhas. Os campos só de contratos em taxa e de entrega
física podem vir inteiramente nulos num pregão em que nenhum desses contratos esteja listado.

Todo valor com parte fracionária é `Decimal` exato, na escala da fonte; inteiros que a fonte envia no
lugar de decimais também são mantidos exatos.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiInstrumentsDerivativesReader

df = BdiInstrumentsDerivativesReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "ASST", "MKT_NM", "XPRTN_DT", "EXRC_PRIC"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um dia sem publicação o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiInstrumentsDerivativesReader(date(2026, 12, 9), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```

Com `path_raw`, as 11 páginas brutas ficam no disco.
