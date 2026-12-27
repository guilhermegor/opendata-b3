---
nav: Fatores primitivos de risco
nav_order: 31
readme_order: 31
readme: |
  [`PrimitiveRiskFactorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/primitive_risk_factors/) — fatores primitivos de risco (`FP{aammdd}.zip`).
---

# **Fatores primitivos de risco (FPR)**

Leitura do arquivo diário de **fatores primitivos de risco** da Pesquisa por Pregão
(`FP{aammdd}.zip`), publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`PrimitiveRiskFactorsReader` baixa o `FP{aammdd}.zip`, que contém outro ZIP com o
`FatoresPrimitivosRisco.txt`: um arquivo separado por `;`, **sem linha de cabeçalho de colunas**.
A primeira linha é o registro de cabeçalho (`01;dd/mm/aaaa`) e as demais são registros `02`, um por
fator de risco.

O layout vem de `FatoresPrimitivosdeRisco-Atualizado2.xlsx` (aba `FPR`, sem data de versão),
conferido contra o arquivo real de `04/12/2026` (3.642 registros).

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DATA` | Data do registro de cabeçalho (`dd/mm/aaaa`), repetida em toda linha | `datetime.date` |
| `TIPO` | Tipo do registro (fixo `02`) | texto |
| `ID_DO_FPR` | ID do FPR | `Int64` |
| `NOME_DO_FPR` | Nome do FPR | texto |
| `FORMATO_DE_VARIACAO` | Formato de variação (1 percentual, 2 _basis points_) | `Int64` |
| `ID_DO_GRUPO_DE_FPR` | ID do grupo de FPR | `Int64` anulável |
| `IDENTIFICACAO_DA_CAMARA_DO_INDICADOR` | Câmara do indicador (fixo `BVMF`) | texto |
| `IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR` | Identificação do instrumento do indicador | texto |
| `ORIGEM_DO_INSTRUMENTO_DO_INDICADO` | Origem do instrumento (4 ISIN, 8 _symbol_, H _clearinghouse_) | texto |
| `BASE` | Base | `Int64` |
| `BASE_DE_INTERPOLACAO` | Base de interpolação | `Int64` |
| `CRITERIO_DE_CAPITALIZACAO` | Critério de capitalização (0 exponencial, 1 linear, 2 preço) | `Int64` |

Nenhuma coluna é decimal. Os identificadores ficam exatos: `ID_DO_FPR` como inteiro e o instrumento
do indicador como texto, pois pode ser um ISIN.

### Nome legível do fator (colunas `INFERIDO_`)

No layout da B3, `NOME_DO_FPR` é `Alfanumérico(15)` — um mnemônico (`PRE`, `VLPETR4`), não uma
descrição, e nenhum arquivo da B3 traz o nome descritivo. Por isso `read()` **acrescenta** duas
colunas, sem layout oficial (prefixo `INFERIDO_`) e sem alterar nenhuma linha nem o `NOME_DO_FPR` cru:

| Coluna | Conteúdo |
|--------|----------|
| `INFERIDO_FPR_DESCR` | Nome legível, ou `<NA>` quando a B3 não o declara |
| `INFERIDO_FPR_DESCR_FONTE` | Fonte do nome (`e-mail B3 10/08/2026`, ou `leitura propria do e-mail B3 10/08/2026` para `CF` + uma letra); `<NA>` quando não há nome |

A única fonte é a tabela de apoio do e-mail oficial da B3 de 10/08/2026: `CFX`/`CFB`/`CFC`…
(curva de commodities), `CIPCA` (cupom IPCA), `CUPOM` (cupom cambial), `DESAGIOLFT` (choque curva
LFT), `FWD*` (curva forward de moeda estrangeira), `GLD` (ouro), `PRE` (taxa pré), `SB_*` (choque
de debêntures), `Y_GOV*` (curva de juros internacional) e `FCY*` (_convenience yield_ usada em
futuros). Nada é nomeado por inferência própria de prefixo: as famílias `FWD*`, `SB_*`, `Y_GOV*` e `FCY*`
são as do próprio e-mail. A única exceção é `CF` + uma letra, leitura nossa da lista aberta
`CFX`/`CFB`/`CFC`…, marcada na coluna de fonte. Tickers, `VL`+ticker e os demais fatores
ficam `<NA>` até haver fonte declarada. O cruzamento com `MP`/`MO`, `FR` e `MT`, que a B3 indica
para ver como cada fator é aplicado, não faz parte desta leitura.

### Diferenças entre o documento e o arquivo real

- `ID_DO_GRUPO_DE_FPR` vem vazio em 154 dos 3.642 registros; o documento não declara o campo como opcional.
- `BASE` e `BASE_DE_INTERPOLACAO` valem `0` na maioria dos registros (3.461); o documento diz "252 ou 360".
- `TIPO`, `IDENTIFICACAO_DA_CAMARA_DO_INDICADOR` e `ORIGEM_DO_INSTRUMENTO_DO_INDICADO` são constantes no arquivo observado.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import PrimitiveRiskFactorsReader

df = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
