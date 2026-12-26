---
nav: Crédito de proventos
nav_order: 8
readme_order: 10
readme: |
  [`BdiSecuritiesEarningsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/securities_earnings/) — os proventos creditados no pregão, por emissor e tipo (`ProventionCreditVariable`).
---

# **Crédito de proventos — BDI**

Leitura da tabela `ProventionCreditVariable` da B3, publicada no Boletim Diário do Pregão: os proventos creditados no pregão, por emissor e tipo.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiSecuritiesEarningsReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. O **layout foi inferido do _payload_ ao vivo**: não há
documento da B3 que defina estas colunas.

Uma linha por crédito, de 1 a 198 por pregão (19 respostas com linhas, 27/11/2026 a 23/12/2026).

> **Não há chave.** Em 18/12/2026, duas linhas da mesma empresa têm código, tipo e datas iguais e
> diferem só em `VALUE`. Não elimine duplicatas pelas colunas de identificação.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | "Emissor": o **nome** do emissor, não um ticker. |
| `CODE` | `str` | "Código ISIN": ISIN, um espaço e um número. |
| `EARNINGS_TYPE` | `str` | "Tipo de provento". |
| `DATE_AGE` | `date` | "Data de aprovação". Nula em 59 das 917 linhas. |
| `VALUE` | `Decimal` | "Valor (R$)", com até 11 casas decimais, lido do texto da fonte. |
| `CREDIT_DATE` | `date` | "Data de crédito"; igual ao pregão pedido nas 917 linhas. |

As datas chegam como texto e viram `date`.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSecuritiesEarningsReader

df = BdiSecuritiesEarningsReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "EARNINGS_TYPE", "VALUE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiSecuritiesEarningsReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
