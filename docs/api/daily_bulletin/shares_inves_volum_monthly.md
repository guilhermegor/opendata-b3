---
nav: Participação dos investidores mensal
nav_order: 20
readme_order: 16
readme: |
  [`BdiSharesInvesVolumMonthlyReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/shares_inves_volum_monthly/) — a participação mensal dos tipos de investidor por mercado (`SharesInvesVolumMonthly`).
---

# **Participação dos investidores mensal — BDI**

Leitura da **participação dos investidores por tipo de mercado** no mês que a B3 informa no texto da
tabela (`SharesInvesVolumMonthly`, "Participação dos investidores mensal"), publicada no Boletim
Diário do Pregão. Em geral é o mês anterior ao do pregão, mas a troca pode atrasar: veja
`REFERENCE_MONTH`.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiSharesInvesVolumMonthlyReader` devolve cinco linhas, uma por tipo de investidor. Os valores são **compras mais
vendas** do mês, em reais.

O **mês de referência** está só no texto da tabela, e só com o nome ("do mês anterior
(Novembro)"). Ele vira `REFERENCE_MONTH` (o dia 1º do mês). O **ano** é o da ocorrência mais
recente desse mês antes do mês de `date_ref`: pedindo janeiro, "Dezembro" é do ano anterior.
A leitura falha com `ValueError` se o texto tiver outra forma ou nomear o mês do próprio
`date_ref`.

A B3 não publica documento para esta tabela: o **layout inferido do payload ao vivo** (19 sessões,
de 27/11 a 23/12/2026) é o contrato.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `INVESTOR_TYPE` | `str` | Tipo de investidor (`TckrSymb` na fonte, renomeada). |
| `VISTA_RS` | `Decimal` | Volume em R$, à vista. |
| `TERM_RS` | `Decimal` | Volume em R$, a termo. |
| `OPTIONS_RS` | `Decimal` | Volume em R$, opções. |
| `OPTIONS_EXERCISE_RS` | `Decimal` | Volume em R$, exercícios de opções. |
| `BLOCK_RS` | `Decimal` | Volume em R$, blocos. |
| `GENERAL_TOTAL_RS` | `Decimal` | Volume em R$, total geral. |
| `VISTA_PART` | `Decimal` | Participação em %, à vista; a fonte envia inteiros. |
| `TERM_PART` | `Decimal` | Participação em %, a termo; a fonte envia inteiros. |
| `OPTIONS_PART` | `Decimal` | Participação em %, opções; a fonte envia inteiros. |
| `OPTIONS_EXERCISE_PART` | `Decimal` | Participação em %, exercícios de opções; a fonte envia inteiros. |
| `BLOCK_PART` | `Decimal` | Participação em %, blocos; a fonte envia inteiros. |
| `GENERAL_TOTAL_PART` | `Decimal` | Participação em %, total geral; a fonte envia inteiros. |
| `VISTA` | `str` | Cabeçalho "à vista" que agrupa as duas colunas; sempre nulo. |
| `TERM` | `str` | Cabeçalho "a termo" que agrupa as duas colunas; sempre nulo. |
| `OPTIONS` | `str` | Cabeçalho "opções" que agrupa as duas colunas; sempre nulo. |
| `OPTIONS_EXERCISE` | `str` | Cabeçalho "exercícios de opções" que agrupa as duas colunas; sempre nulo. |
| `BLOCK` | `str` | Cabeçalho "blocos" que agrupa as duas colunas; sempre nulo. |
| `GENERAL_TOTAL` | `str` | Cabeçalho "total geral" que agrupa as duas colunas; sempre nulo. |
| `REFERENCE_MONTH` | `date` | Primeiro dia do mês de referência. |

Medido nas 19 sessões:

- A participação é o volume da linha sobre a soma das cinco linhas do mercado, arredondada
  (erro de até 0,5 ponto nas 570 participações).
- Em 01/12/2026 a tabela ainda trazia **Outubro**, não Novembro.
- Os textos só trouxeram Outubro e Novembro: a virada de ano não foi observada.
- `GENERAL_TOTAL_RS` pode diferir em R$ 1 da soma dos cinco mercados.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSharesInvesVolumMonthlyReader

df = BdiSharesInvesVolumMonthlyReader(date(2026, 12, 22)).read()
print(df[["INVESTOR_TYPE", "GENERAL_TOTAL_PART", "REFERENCE_MONTH"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.
