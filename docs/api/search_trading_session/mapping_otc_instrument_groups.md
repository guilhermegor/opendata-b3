---
nav: Grupos de instrumentos OTC
nav_order: 33
readme_order: 33
readme: |
  [`MappingOtcInstrumentGroupsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/mapping_otc_instrument_groups/) — grupos de instrumentos otc (`MO{aammdd}.zip`).
---

# **Mapeamento de grupos de instrumentos OTC**

Leitura do arquivo diário **mapeamento de grupos de instrumentos otc** da Pesquisa por Pregão (`MO{aammdd}.zip`),
publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`MappingOtcInstrumentGroupsReader` baixa o `MO{aammdd}.zip`, que contém outro ZIP com o `MapeamentoGruposInstrumentosOTC.txt`: um arquivo
separado por `;`, **sem linha de cabeçalho de colunas**. A primeira linha é o registro de
cabeçalho (`01;dd/mm/aaaa`) e as demais são registros `02`.

O layout vem de `MapeamentodeGruposdeInstrumentosOTC-Atualizado2.xlsx` (aba `MAPEAMENTO INSTRUMENTOS OTC`), conferido contra arquivos reais de cinco sessões
entre 28/11/2025 e 07/12/2026.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DATA` | Data do registro de cabeçalho, repetida em toda linha | `datetime.date` |
| `TIPO` | Tipo do registro (fixo `02`) | texto |
| `ID_DO_GRUPO_DE_INSTRUMENTOS` | ID do grupo de instrumentos | `Int64` |
| `IDENTIFICACAO_DA_CAMARA_DO_ATIVO_OBJETO` | Câmara do ativo-objeto (`BVMF`) | texto |
| `IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO` | Instrumento do ativo-objeto (pode ser ISIN) | texto |
| `ORIGEM_DO_INSTRUMENTO_DO_ATIVO_OBJETO` | Origem do instrumento (`8`) | texto |
| `ID_DA_FORMULA_DE_RISCO` | ID da fórmula de risco | `Int64` |
| `ID_DO_FPR` | ID do FPR | `Int64` |
| `ID_DO_QUALIFICADOR` | ID do qualificador | `Int64` |
| `DESCRICAO_DO_QUALIFICADOR` | Descrição do qualificador | texto |

### Diferenças entre o documento e o arquivo real

- Nenhuma: o arquivo observado confere com o documento.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import MappingOtcInstrumentGroupsReader

df = MappingOtcInstrumentGroupsReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
