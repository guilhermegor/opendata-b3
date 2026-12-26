---
nav: Parâmetros de grupos de instrumentos
nav_order: 32
readme_order: 32
readme: |
  [`InstrumentGroupParametersReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instrument_group_parameters/) — parâmetros de grupos de instrumentos (`PG{aammdd}.zip`).
---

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
| `DATA` | Data do registro de cabeçalho, repetida em toda linha | `datetime.date` |
| `TIPO` | Tipo do registro (fixo `02`) | texto |
| `ID_DO_GRUPO_DE_INSTRUMENTOS` | ID do grupo de instrumentos | `Int64` |
| `MERCADO` | Mercado | `Int64` |
| `NOME_DA_CLASSIFICACAO` | Classificação | texto |
| `PRAZO_MINIMO_PARA_ENCERRAMENTO` | Prazo mínimo de encerramento (holding period) | `Int64` |
| `LIMITE_DE_LIQUIDEZ` | Liquidity limit (17.4) | `Decimal` |
| `PRAZO_PARA_SUBCARTEIRA` | Prazo do subportfólio | `Int64` |
| `PRAZO_DE_LIQUIDACAO` | Prazo de liquidação | `Int64` |
| `PRAZO_DE_LIQUIDACAO_NO_VENCIMENTO` | Prazo de liquidação no vencimento | `Int64` |
| `DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS` | Início do intervalo de vencimento | `datetime.date` |
| `DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS` | Fim do intervalo de vencimento | `datetime.date` |
| `INDICADOR_MODELO_GENERICO` | Indicador de modelo genérico (0/1) | `Int64` |

### Diferenças entre o documento e o arquivo real

- `LIMITE_DE_LIQUIDEZ` veio vazio em 100% das linhas nas cinco sessões amostradas; fica `Decimal` nulo e nunca foi visto preenchido.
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
