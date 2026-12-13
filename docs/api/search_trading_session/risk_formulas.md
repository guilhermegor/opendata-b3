---
nav: Fórmulas de risco
nav_order: 34
readme_order: 34
readme: |
  [`RiskFormulasReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/risk_formulas/) — fórmulas de risco (`FR{aammdd}.zip`).
---

# **Fórmulas de risco**

Leitura do arquivo diário **fórmulas de risco** da Pesquisa por Pregão (`FR{aammdd}.zip`),
publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`RiskFormulasReader` baixa o `FR{aammdd}.zip`, que contém outro ZIP com o `FormulasRisco.txt`: um arquivo
separado por `;`, **sem linha de cabeçalho de colunas**. A primeira linha é o registro de
cabeçalho (`01;dd/mm/aaaa`) e as demais são registros `02`.

O layout vem de `FormulasdeRisco-Atualizado2.xlsx` (aba `FÓRMULAS DE RISCO`), conferido contra arquivos reais de cinco sessões
entre 28/11/2025 e 07/12/2026.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DATA` | Data do registro de cabeçalho, repetida em toda linha | `datetime.date` |
| `TIPO` | Tipo do registro (fixo `02`) | texto |
| `ID_DA_FORMULA_DE_RISCO` | ID da fórmula de risco | `Int64` |
| `NOME_DA_FORMULA_DE_RISCO` | Nome da fórmula | texto |

### Diferenças entre o documento e o arquivo real

- Nenhuma: o arquivo observado confere com o documento.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import RiskFormulasReader

df = RiskFormulasReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
