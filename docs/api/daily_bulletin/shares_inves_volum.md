---
nav: Participação dos investidores
nav_order: 20
readme_order: 16
readme: |
  [`BdiSharesInvesVolumReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/shares_inves_volum/) — a participação dos tipos de investidor no volume, acumulada no mês (`SharesInvesVolum`).
---

# **Participação dos investidores — BDI**

Leitura da **participação dos investidores**, acumulada no mês (tabela `SharesInvesVolum` da B3, "Participação dos investidores"), publicada no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiSharesInvesVolumReader` devolve cinco linhas, uma por tipo de investidor. A **data de referência** está só no
texto da tabela ("Dados acumulados do início do mês até o dia dd/mm/aaaa") e vira a coluna
`REFERENCE_DATE`; se o texto tiver outra forma, a leitura falha com `ValueError`. Nas 19 sessões
ela ficou **dois pregões antes** do `date_ref`.

Os códigos de campo da B3 não dizem o que guardam (`Sales` traz a participação nas compras), então
os nomes seguem os **rótulos** da B3: `TckrSymb` → `INVESTOR_TYPE`, `Purchase` → `PURCHASE_VLM`,
`Sales` → `PURCHASE_PARTICIPATION`, `Partmil` → `SALES_VLM`, `PartPer` → `SALES_PARTICIPATION`.

A B3 não publica documento para esta tabela: o **layout inferido do payload ao vivo** (19 sessões,
de 27/11 a 23/12/2026) é o contrato.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `INVESTOR_TYPE` | `str` | Tipo de investidor (`TckrSymb` na fonte). |
| `PURCHASE_VLM` | `Decimal` | Compras, em **milhares de reais** (`Purchase` na fonte). |
| `PURCHASE_PARTICIPATION` | `Decimal` | Participação, em %, sobre **compras mais vendas** (`Sales` na fonte). |
| `SALES_VLM` | `Decimal` | Vendas, em **milhares de reais** (`Partmil` na fonte). |
| `SALES_PARTICIPATION` | `Decimal` | Participação, em %, sobre **compras mais vendas** (`PartPer` na fonte). |
| `REFERENCE_DATE` | `date` | Até quando os valores acumulam. |

Medido nas 19 sessões:

- A B3 descreve a participação como "em relação ao total de compras" (ou de vendas), mas ela é
  sobre **compras mais vendas**: confere, com folga de 0,01, nas 190 participações (95 linhas).
  Por isso cada coluna soma cerca de 50, não 100.
- O total de compras difere do total de vendas em até R$ 2 mil.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSharesInvesVolumReader

df = BdiSharesInvesVolumReader(date(2026, 12, 22)).read()
print(df[["INVESTOR_TYPE", "PURCHASE_PARTICIPATION", "REFERENCE_DATE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.
