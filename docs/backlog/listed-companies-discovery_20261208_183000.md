# Descoberta — `listedCompaniesProxy` (empresas listadas) — #248

Ledger da branch `docs/248-listed-companies-discovery`. Descoberta apenas: nenhum código de
produção. Sondagem feita em 2026-12-08 com verificação TLS **ligada** (`requests` padrão).
Respostas brutas arquivadas fora do repositório (`dl248/`, lidas com `python -I`).

Não contradiz `theoretical-portfolios_20261208_150000.md`: aquele registro diz que os leitores
de carteira teórica não usam `listedCompaniesProxy` e deixa o bug da página 0 para o leitor que
o usar (este). O catálogo de 105 produtos (`public-layout-decision_20260722_181203.md`) só lista
`indexProxy` e `securitiesVolatilityProxy` na seção `market_data`; a regra daquele documento é
agrupar por host + caminho (`sistemaswebb3-listados…/*Proxy/` → `market_data`), então a família
nova cai na mesma seção sem criar `listed_companies`.

## Contrato comum

- URL: `https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/<rota>/<base64(JSON)>`,
  `GET`, sem cabeçalhos obrigatórios (nem `User-Agent` customizado), sem cookies.
- **TLS: a verificação funciona**; o `verify=False` da semente é desnecessário. Este pacote não
  o desabilita.
- Payload JSON compacto codificado em base64 padrão.
- `language`: `pt-br` ou `en-us`. Na listagem e na árvore setorial só muda o rótulo traduzido;
  em `GetListedCashDividends` `en-us` troca o formato (`08/21/2026`, `0.67`) — **usar só
  `pt-br`** (datas `dd/mm/aaaa`, decimal com vírgula) para um parse único.
- Erros não viram HTTP 4xx: payload incompleto devolve 200 com `results: []` (ex.: sem
  `pageSize` → `pageSize: -1`, `totalPages: -3581`).

## Rotas

### 1. `GetInitialCompanies` — MANTER (`market_data`)

Payload `{"language","pageNumber","pageSize"}`. Resposta `application/json`:
`{"page":{"pageNumber","pageSize","totalRecords","totalPages"},"results":[...]}`.

- Paginação: **`totalPages`/`totalRecords` vêm na resposta** (3581 registros; 36 páginas com
  `pageSize=100`); não é preciso parar na página vazia. Página além do fim devolve
  `results: []` com `totalPages` preenchido.
- **`pageSize` máximo: entre 120 e 199.** 120 funciona (30 páginas); 200, 500 e 1000 devolvem
  `results: []` com `totalRecords: null`. Fixar 100 (valor da semente) e falhar alto se
  `results` vier vazio com `totalRecords` nulo, em vez de concluir "acabou".
- **Bug da semente confirmado: `pageNumber=0` devolve exatamente a página 1** (resultados
  idênticos). Começar em 1.
- Percorrer 1..36 rendeu 3581 linhas, 3581 `codeCVM` únicos, 3255 `cnpj` únicos (CNPJ repete
  entre emissores/classes).

Campos de `results[]` (todos `str`, sem nulos na listagem completa):

| Chave | Coluna proposta | Observação |
|---|---|---|
| `codeCVM` | `CODE_CVM` | código CVM da companhia (chave) |
| `issuingCompany` | `ISSUING_COMPANY` | prefixo de 4 letras do ticker (ex. `PETR`) |
| `companyName` | `COMPANY_NAME` | razão social |
| `tradingName` | `TRADING_NAME` | nome de pregão; é a chave de `GetListedCashDividends` |
| `cnpj` | `CNPJ` | 14 dígitos, sem máscara; usar `_internal.utils.br_identifiers` |
| `marketIndicator` | `MARKET_INDICATOR` | código numérico em texto (9 valores: `99`, `1`, `8`, `18`, `16`, `17`, ...) |
| `typeBDR` | `TYPE_BDR` | `""` na maioria |
| `dateListing` | `DATE_LISTING` | `dd/mm/aaaa`; `31/12/9999` (2555 linhas) é sentinela "sem data" |
| `status` | `STATUS` | sempre `A` (ativa) na amostra completa |
| `segment` | `SEGMENT` | texto pt-br (90 valores; `Não Classificados` 3028) |
| `segmentEng` | `SEGMENT_ENG` | texto en (91 valores; contém lixo `E` para `Não Classificado`) |
| `type` | `TYPE` | código em texto (`7`, `1`, `4`, `6`, `2`, `99`) |
| `market` | `MARKET` | `""`, `DRE`, `NM`, `N1`, `N2`, `MB`, ... |

Tipos: tudo texto no contrato; `dateListing` → data com sentinela tratada como nula **documentada**
(não descartar silenciosamente). Dono: `market_data`. Fronteira com `opendata-cvm`: o cadastro
`cad_cia_aberta` da CVM (CSV) tem `CD_CVM`, `CNPJ_CIA`, `DENOM_SOCIAL`, `DENOM_COMERC`, `SETOR_ATIV`,
`SIT` — superconjunto cadastral; o que é só da B3 aqui: `issuingCompany` (ticker-raiz),
`tradingName`, `marketIndicator`, `market` (segmento de listagem NM/N1/N2/MB), `typeBDR`,
`dateListing`, classificação setorial da B3. Sobreposição `codeCVM`↔`CD_CVM` deve servir de
chave de junção, não de duplicação.

### 2. `GetIndustryClassification` — MANTER (`market_data`, tabela de referência)

Payload `{"language"}`. Resposta `text/plain` (JSON) — **sem paginação**, 13 setores
(4,8 kB), lista de `{"sector": str, "subSectors": [{"describle": str, "segment": [str]}]}`.
Árvore setor → subsetor → segmento; achatada em 1 linha por segmento:
`SECTOR`, `DESCRIBLE` (grafia da fonte, sem corrigir), `SEGMENT`. Idioma: `pt-br` (rótulos
casam com `segment` da listagem pt-br, permitindo junção por texto). Barato (1 chamada); serve
de dicionário para a listagem.

### 3. `GetDetail` — ADIAR

Payload `{"codeCVM","language"}`. `text/plain` com 1 objeto; **companhia sem detalhe volta `{}`
com 200** (36 de 80 `codeCVM` testados; os `Não Classificados` quase sempre). Campos
(todos `str`, exceto onde indicado): `issuingCompany`, `companyName`, `tradingName`, `cnpj`
(`str|null`), `industryClassification` (`"Setor / Subsetor / Segmento"` em um texto),
`industryClassificationEng` (sempre `null`), `activity` (`str|null`), `website`, `hasQuotation`
(`S`/`N`), `status`, `marketIndicator`, `market`, `institutionCommon`, `institutionPreferred`,
`code` (`str|null`), `codeCVM`, `lastDate` (`dd/mm/aaaa hh:mm:ss`), `otherCodes`
(`list[{code, isin}]|null`), `hasEmissions` (bool), `hasBDR` (bool), `typeBDR` (null),
`describleCategoryBVMF` (null), `dateQuotation` (`str|null`).

Por que adiar: custa 1 requisição por companhia (3581), mais da metade vazia, e o único dado
novo de valor — `otherCodes` (ticker↔ISIN) — tem fonte melhor no arquivo de instrumentos
(`b3_instruments_file`, seção `search_trading_session`). Reabrir se aparecer demanda de ISIN por
emissor ou `institutionCommon/Preferred` (escriturador). Se um dia entrar: coluna `OTHER_CODES`
explodida (1 linha por `code`+`isin`).

### 4. `GetListedCashDividends` — MANTER (`market_data`)

Payload `{"language","pageNumber","pageSize","tradingName"}`; **`tradingName` obrigatório**
(ausente ou vazio → `totalRecords: 0`). Pagina por `page.totalPages` (PETROBRAS: 343
registros, 18 páginas com `pageSize=20`). Nome desconhecido ou sem proventos (ex. `1461 INVEST`)
→ `totalRecords: 0`, não é erro. Nomes com espaço funcionam.

Campos de `results[]` (`pt-br`, todos `str`, `corporateActionPrice` é `str|null`):

| Chave | Coluna proposta | Tipo alvo |
|---|---|---|
| `typeStock` | `TYPE_STOCK` | texto (`ON`/`PN`) |
| `dateApproval` | `DATE_APPROVAL` | data `dd/mm/aaaa` |
| `valueCash` | `VALUE_CASH` | `Decimal` (vírgula decimal, até 8 casas) |
| `ratio` | `RATIO` | `Decimal` |
| `corporateAction` | `CORPORATE_ACTION` | texto (`DIVIDENDO`, `JRS CAP PROPRIO`, `RENDIMENTO`) |
| `lastDatePriorEx` | `LAST_DATE_PRIOR_EX` | data |
| `dateClosingPricePriorExDate` | `DATE_CLOSING_PRICE_PRIOR_EX_DATE` | data |
| `closingPricePriorExDate` | `CLOSING_PRICE_PRIOR_EX_DATE` | `Decimal` |
| `quotedPerShares` | `QUOTED_PER_SHARES` | `Decimal`/inteiro |
| `corporateActionPrice` | `CORPORATE_ACTION_PRICE` | `Decimal`, nulo permitido |
| `lastDateTimePriorEx` | `LAST_DATE_TIME_PRIOR_EX` | ISO `aaaa-mm-ddThh:mm:ss` |

A resposta **não traz o emissor**: o leitor deve acrescentar a coluna de chave (`TRADING_NAME`,
do argumento) senão linhas de empresas diferentes ficam indistinguíveis. Dinheiro e preços em
`Decimal` a partir do texto (`Decimal("0.67407131")`), nunca `float`. Fronteira: `opendata-cvm`
não tem proventos de companhias abertas (só `Dividend_Yield_Mes` de FII/FIAGRO) — dado só da B3.
Custo: 1 chamada por página por companhia; leitor recebe a lista de `tradingName` explicitamente
(padrão: nada baixado em massa), com helper opcional que itera a listagem. `ITAUUNIBANCO` já
tem 962 registros (49 páginas).

## Decisão resumida

| Rota | Decisão | Seção |
|---|---|---|
| `GetInitialCompanies` | manter | `market_data` |
| `GetIndustryClassification` | manter | `market_data` |
| `GetDetail` | adiar | (`market_data` se reaberto) |
| `GetListedCashDividends` | manter | `market_data` |

Nenhuma rota descartada. Nova seção `listed_companies` **não** criada (regra host+caminho).

## Rascunho da issue de implementação (NÃO arquivada)

**Título:** `feat(market_data): add listed-companies readers (companies, industry classification, cash dividends)`

**Milestone sugerido:** o mesmo da família `market_data` / carteiras teóricas (leitores
`sistemaswebb3-listados`).

### Objetivo

Três leitores em `market_data` sobre `listedCompaniesProxy`, a partir da descoberta #248
(`docs/backlog/listed-companies-discovery_20261208_183000.md`). Reaproveitar o downloader HTTP
e o padrão de leitor de `indexProxy` (carteiras teóricas, #310); não reimplementar.

### Leitores

1. `B3ListedCompanies` — `GetInitialCompanies`; pagina de 1 a `totalPages` (nunca 0), `pageSize=100`,
   falha se `results` vazio com `totalRecords` nulo.
2. `B3IndustryClassification` — `GetIndustryClassification`, achatado `SECTOR`/`DESCRIBLE`/`SEGMENT`.
3. `B3ListedCashDividends` — `GetListedCashDividends`, parâmetro `trading_names`, coluna `TRADING_NAME`
   acrescentada, pagina por `totalPages`.

### Contratos

Colunas = chaves JSON da fonte em UPPER_SNAKE (tabelas acima), sem tradução. Datas `dd/mm/aaaa`
→ `date`; `31/12/9999` em `DATE_LISTING` → nulo documentado; valores monetários e razões
`Decimal`; códigos (`MARKET_INDICATOR`, `TYPE`) permanecem texto. Idioma fixo `pt-br`.
TLS verificado; sem `verify=False`. Contratos em `_internal/config/contracts/`.

### Fixtures

Recortes reais pequenos (1 página de 5 linhas de cada rota; dividendos de PETROBRAS p1; `{}`;
página vazia; página 0) em `tests/` fixtures; testes de: página 0 não duplica, fim por
`totalPages`, `pageSize` > limite falha alto, sentinela de data, `Decimal` exato, `trading_name`
sem proventos → DataFrame vazio tipado.

### Documentação

Páginas em `docs/api/market_data/`, exemplos pt-BR, README, registro no `__init__`/nav.
Disclaimer: dados cadastrais da CVM ficam em `opendata-cvm` (`cad_cia_aberta`, junção por
`CODE_CVM`↔`CD_CVM`).

### Fora de escopo

`GetDetail` (adiado; reabrir para ISIN por emissor / escriturador).

```surface
src/opendata_b3/market_data/__init__.py
src/opendata_b3/market_data/b3_listed_companies.py
src/opendata_b3/market_data/b3_industry_classification.py
src/opendata_b3/market_data/b3_listed_cash_dividends.py
src/opendata_b3/_internal/config/contracts/b3_listed_companies.*
src/opendata_b3/_internal/config/contracts/b3_industry_classification.*
src/opendata_b3/_internal/config/contracts/b3_listed_cash_dividends.*
tests/unit/market_data/test_b3_listed_*.py
tests/fixtures/market_data/b3_listed_*
docs/api/market_data/b3_listed_*.md
docs/api/index.md
mkdocs.yml
README.md
docs/backlog/listed-companies-implementation_*.md
```

## Pendências

- [x] Sondar as quatro rotas, paginação, cabeçalhos, TLS
- [x] Fronteira com `opendata-cvm`
- [x] Decisão por rota
- [x] Rascunho da issue de implementação (a arquivar pelo responsável)
