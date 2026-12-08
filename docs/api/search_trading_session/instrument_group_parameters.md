# **Parâmetros de grupos de instrumentos**

Leitura do arquivo diário **parâmetros de grupos de instrumentos** da Pesquisa por Pregão (`PG{aammdd}.zip`),
publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`InstrumentGroupParametersReader` baixa o `PG{aammdd}.zip`, que contém outro ZIP com o `ParametrosGruposInstrumentos.txt`: um arquivo
separado por `;`, **sem linha de cabeçalho de colunas**. A primeira linha é o registro de
cabeçalho (`01;dd/mm/aaaa`) e as demais são registros `02`.

O layout vem de `ParametrosdeGruposdeInstrumentos-Atualizado.xlsx` (aba `PARÂMETROS GRUPOS DE INSTRUMENT`), conferido contra arquivos reais de cinco sessões
entre 28/11/2025 e 07/12/2026.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DT_REF` | Data do registro de cabeçalho, repetida em toda linha | `datetime.date` |
| `RCRD_TP` | Tipo do registro (fixo `02`) | texto |
| `INSTRM_GRP_ID` | ID do grupo de instrumentos | `Int64` |
| `MKT_CD` | Mercado | `Int64` |
| `CLSSFCTN_NM` | Classificação | texto |
| `MIN_CLSNG_TERM` | Prazo mínimo de encerramento (holding period) | `Int64` |
| `LIQDTY_LIMIT` | Liquidity limit (17.4) | `Decimal` |
| `SUBPRTFL_TERM` | Prazo do subportfólio | `Int64` |
| `STLMT_TERM` | Prazo de liquidação | `Int64` |
| `STLMT_TERM_AT_MATRTY` | Prazo de liquidação no vencimento | `Int64` |
| `MATRTY_INTRVL_START_DT` | Início do intervalo de vencimento | `datetime.date` |
| `MATRTY_INTRVL_END_DT` | Fim do intervalo de vencimento | `datetime.date` |
| `GENRC_MODEL_INDCTR` | Indicador de modelo genérico (0/1) | `Int64` |

### Diferenças entre o documento e o arquivo real

- `LIQDTY_LIMIT` veio vazio em 100% das linhas nas cinco sessões amostradas; fica `Decimal` nulo e nunca foi visto preenchido.
- As datas do intervalo chegam `dd/mm/aaaa` e são lidas dia-primeiro; só uma linha as traz preenchidas.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import InstrumentGroupParametersReader

df = InstrumentGroupParametersReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
