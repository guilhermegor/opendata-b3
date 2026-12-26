---
nav: Volume médio mensal de ações
nav_order: 24
readme_order: 20
readme: |
  [`BdiStocksMonthlyVolumesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_monthly_volumes/) — o volume médio diário negociado em ações, mês a mês, em R$ milhões (`AverageChart`).
---

# **Volume médio mensal de ações — BDI**

Leitura da tabela `AverageChart` da B3, publicada no Boletim Diário do Pregão: o volume médio diário negociado em ações, mês a mês, em R$ milhões.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiStocksMonthlyVolumesReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. A B3 não publica documento de layout para esta tabela: o
**layout foi inferido do _payload_ ao vivo**.

Uma linha por mês (`RPT_DT` é único), com a média diária do volume em **R$ milhões**, segundo o
título da tabela ("Médias diárias – volume em um ano").

Medido em 42 respostas (26/10/2026 a 24/12/2026):

- 13 linhas: os 12 meses anteriores, datados no dia 1, e o mês corrente, datado no **pregão
  pedido**. A resposta de 24/12/2026 veio com 12 linhas, sem o mês corrente.
- Os valores de meses encerrados não mudaram entre as respostas. O valor de outubro/2026 visto em
  30/10 (60.897,50) difere do publicado em novembro (60.899,21).
- Esta tabela responde a pregões mais antigos que as demais do BDI (na amostra, desde 26/10/2026).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | "Data". |
| `TCKR_SYMB` | `date` | Também rotulada "Data": repete `RPT_DT` nas 545 linhas; **não** é um ticker. |
| `LAST_PRIC` | `Decimal` | "Médias", em R$ milhões; **não** é um preço. |

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiStocksMonthlyVolumesReader

df = BdiStocksMonthlyVolumesReader(date(2026, 12, 22)).read()
print(df[["RPT_DT", "LAST_PRIC"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiStocksMonthlyVolumesReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
