---
nav: Cadastro de instrumentos (ações)
nav_order: 28
readme_order: 30
readme: |
  [`BdiInstrumentsEquitiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/instruments_equities/) — o cadastro dos instrumentos de ações e afins (`InstrumentsEquities`).
---

# **Cadastro de instrumentos (ações) — BDI**

Leitura do cadastro dos instrumentos de ações e afins (tabela `InstrumentsEquities` da B3),
publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiInstrumentsEquitiesReader` baixa a tabela de um pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com
**uma linha por instrumento**: ações, _units_, BDRs, fundos, ETFs, direitos, lotes fracionários e de
bloco, termo e as opções sobre eles, com ativo, segmento, mercado, janela de negociação, ISIN, código
CFI, termos da opção, dias de liquidação, nome do emissor e valor de mercado.

É um **contrato de coluna completa**: as 31 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. O layout é o glossário oficial _Cadastro de
Instrumentos (Listados)_ (`Glossario InstrumentsConsolidatedFile 2024.pdf`, versão de 02/02/2024),
conferido contra respostas **ao vivo** de 18/11 e 09/12/2026. O glossário descreve os 52 campos do
arquivo inteiro de instrumentos listados; a tabela serve **31** deles, na mesma ordem do glossário,
e todos os 31 estão definidos nele, de modo que nenhuma coluna precisou de nome `INFERIDO_`. Doze
deles só existem do lado de ações (`DstrbtnId`, `PricFctr`, `DaysToSttlm`, `SrsTpNm`, `PrtcnFlg`,
`AutomtcExrcInd`, `SpcfctnCd`, `CrpnNm`, `CorpActnStartDt`, `CtdyTrtmntTpNm`, `MktCptlstn` e
`CorpGovnLvlNm`); os outros 21 campos do glossário (`PureGoldWght` e os termos de derivativos) esta
tabela não serve.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data de referência: o pregão pedido. |
| `TCKR_SYMB` | `string` | Código do instrumento, único por linha. |
| `ASST` | `string` | Ativo (código-base) associado. |
| `ASST_DESC` | `string` | Descrição do ativo, com o preenchimento de espaços da fonte. |
| `SGMT_NM` | `string` | Segmento: `CASH`, `EQUITY CALL`, `EQUITY PUT`, `ODD LOT`, `FORWARD`… |
| `MKT_NM` | `string` | Mercado: `EQUITY-CASH`, `EQUITY-DERIVATE`, `FIXED INCOME`, exercício de opção. |
| `SCTY_CTGY_NM` | `string` | Categoria (`SHARES`, `FUNDS`, `BDR`, `OPTION ON EQUITIES`…). |
| `XPRTN_DT` | `date` | Vencimento; só em opções. A fonte envia a hora (`T20:59:59`), que é descartada. |
| `TRADG_START_DT` | `date` | Início da negociação. |
| `TRADG_END_DT` | `date` | Fim da negociação; `9999-12-31` significa "sem fim". |
| `ISIN` | `string` | Código ISIN. |
| `CFICD` | `string` | Código CFI. |
| `OPTN_TP` | `string` | `Call` ou `Put`; só em opções. |
| `ALLCN_RND_LOT` | `Int64` | Tamanho do lote de alocação (`1`, `10`, `100`). |
| `TRADG_CCY` | `string` | Moeda de negociação (`BRL`). |
| `DLVRY_TP_NM` | `string` | Tipo de entrega da opção (`FINANCIAL`). |
| `EXRC_PRIC` | `Decimal` | Preço de exercício, exato (`1500`, `23.25`); só em opções. |
| `OPTN_STYLE` | `string` | Estilo da opção: `AMER` ou `EURO`. |
| `PRM_UPFRNT_IND` | `string` | Prêmio pago antecipadamente (`true`, como a fonte envia). |
| `DSTRBTN_ID` | `Int64` | Identificador de distribuição. |
| `PRIC_FCTR` | `Decimal` | Fator de preço (`1`, `10`, `100`, `1000`). |
| `DAYS_TO_STTLM` | `Int64` | Dias até a liquidação. |
| `SRS_TP_NM` | `string` | Tipo de série da opção (`SEM CORRECAO`, `OPCOES EM PONTOS DE INDICES`). |
| `PRTCN_FLG` | `string` | Indicador de proteção (`true`/`false`). |
| `AUTOMTC_EXRC_IND` | `string` | Indicador de exercício automático (`true`/`false`). |
| `SPCFCTN_CD` | `string` | Especificação (`PN  ED  N2`, `CI`…), com os espaços da fonte. |
| `CRPN_NM` | `string` | Nome da empresa ou do fundo emissor. |
| `CORP_ACTN_START_DT` | `date` | Início de evento corporativo; `9999-12-31` quando não há. |
| `CTDY_TRTMNT_TP_NM` | `string` | Tratamento de custódia: `FUNGIBLE` ou `NON FUNGIBLE`. |
| `MKT_CPTLSTN` | `Decimal` | Valor de mercado, exato. |
| `CORP_GOVN_LVL_NM` | `string` | Nível de governança (`NOVO MERCADO`, `NIVEL 2`, `NIVEL 1`…). |

### Paginado de verdade — e pesado

A tabela tem **uma linha por instrumento**. Em 09/12/2026 foram 71 958 linhas em 72 páginas de 1 000
(a última com 958), seguidas de uma página vazia, então `int_max_pages` é `None` e o _reader_ lê até
a página vazia, como manda a base; a resposta traz `pageCount` 72. Em 18/11/2026 a tabela tinha
83 727 linhas (84 páginas). O _ticker_ é único por linha, e a ordem padrão já é por _ticker_; o
_reader_ pede `?sort=TckrSymb` mesmo assim, para que a fronteira entre páginas continue estável se a
B3 mudar o padrão. Cada pregão custa dezenas de requisições.

A resposta declara `limitDate` `D-21`, a janela de dias que o serviço atende. Um pregão sem dados
(feriado como 20/11/2026, fim de semana como 05/12/2026) devolve um `DataFrame` vazio, com as
colunas do contrato.

### Onde o glossário e a fonte diferem

Nenhuma diferença de campos, ordem ou significado entre os 31 campos servidos e o glossário.
Diferem só a grafia e o tipo de alguns valores, e o _reader_ publica o que a fonte envia:

- **Inteiros no lugar de decimais**: o preço de exercício chega como inteiro (`1500`) ou decimal
  (`23.25`) na mesma coluna. Fica `Decimal` exato, assim como fator de preço e valor de mercado.
- **Indicadores** chegam como texto minúsculo (`true`, `false`); o _reader_ não os converte.
- **Datas** chegam com hora; o vencimento de opção traz `T20:59:59`, que é descartada.
- **Texto** preserva o preenchimento de espaços (`PETROBRAS   PN  ED  N2`) e acentos.

### Colunas nulas

Nenhuma coluna é inteiramente nula em 09/12/2026 (71 958 linhas) nem em 18/11/2026 (83 727). Dentro
de um tipo de instrumento, porém, há colunas que só valem para ele — é do cadastro, não uma falha de
leitura. Em 09/12/2026: `OPTN_TP`, `DLVRY_TP_NM`, `EXRC_PRIC`, `OPTN_STYLE`, `PRM_UPFRNT_IND`,
`SRS_TP_NM`, `PRTCN_FLG` e `AUTOMTC_EXRC_IND` em 8 063 linhas (só opções); `XPRTN_DT` em 7 978
(só opções e alguns instrumentos a termo); `CRPN_NM` em 64 291, `CTDY_TRTMNT_TP_NM` em 64 023,
`CORP_ACTN_START_DT` em 64 915 e `MKT_CPTLSTN` em 64 923 (preenchidos só no mercado à vista e no
termo); `CORP_GOVN_LVL_NM` em 70 731 (só empresas com nível de governança); `SCTY_CTGY_NM`,
`DSTRBTN_ID` e `SPCFCTN_CD` em 179; `DAYS_TO_STTLM` em 934; `ALLCN_RND_LOT` e `PRIC_FCTR` em 92;
`ASST_DESC` em 95; `CFICD` em 86; `TRADG_START_DT` em 172; `TRADG_CCY` em 7.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiInstrumentsEquitiesReader

df = BdiInstrumentsEquitiesReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "ASST", "SGMT_NM", "ISIN", "MKT_CPTLSTN"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um dia sem publicação o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiInstrumentsEquitiesReader(date(2026, 12, 9), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```

Com `path_raw`, as 73 páginas brutas (72 de dados e a vazia) ficam no disco.
