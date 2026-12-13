---
nav: "Instrumentos indicadores"
nav_order: 26
readme_order: 29
readme: |
  [`InstrumentsFileIndicatorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/instruments_file_indicators/) — instrumentos indicadores (`II{aammdd}.zip`).
---

# **Instrumentos indicadores (BVBG.029.02)**

Leitura do cadastro de **instrumentos indicadores** da Pesquisa por Pregão (`II{aammdd}.zip`),
publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`InstrumentsFileIndicatorsReader` baixa o `II{aammdd}.zip`, um ZIP dentro de um ZIP com um ou mais
XML `BVBG.029.02` (_snapshots_ do dia). Lê o de maior `CreDtAndTm`, como o arquivo de instrumentos,
e devolve uma linha por indicador (`<Inds>`).

O layout vem do _Catálogo de Mensagens e Arquivos — Cadastro de Instrumento_ v2.6 (24/10/2017),
seção `BVBG.029.02 - IndicatorReport`, conferido contra o arquivo real de `07/12/2026`
(2.764 indicadores no último _snapshot_).

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `RPT_DT` | `RptParams/RptDtAndTm/Dt` | `datetime.date` |
| `ACTVTY_IND`, `FRQCY`, `NET_POS_ID`, `UPD_TP` | Parâmetros do relatório | texto |
| `OTHR_ID`, `OTHR_ID_TP`, `MKT_IDR_CD` | Identificação do instrumento | texto |
| `INSTRM_NM`, `INSTRM_DESC`, `SGMT`, `MKT`, `ASST`, `SCTY_CTGY` | Informações do instrumento | texto |
| `TP_CD`, `ECNC_IND_DESC`, `BASE_CD`, `VAL_TP_CD`, `NTRY_REF_CD` | Detalhes do indicador | texto |
| `DCML_PRCSN`, `MTRTY` | Casas decimais e vencimento | `Int64` |

Nenhuma coluna é um valor decimal: `DCML_PRCSN` é uma contagem de casas.

### Diferenças entre o documento e o arquivo real

- Nenhuma divergência de campos. `ACTVTY_IND`, `NET_POS_ID` e `UPD_TP` são constantes (o catálogo
  os marca como não usados pela B3).
- O arquivo de `28/11/2025` veio como ZIP vazio; o _reader_ falha com `ValueError` nesse caso.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import InstrumentsFileIndicatorsReader

df = InstrumentsFileIndicatorsReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
