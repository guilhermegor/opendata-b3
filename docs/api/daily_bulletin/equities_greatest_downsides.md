---
nav: Mercado à vista, maiores baixas
nav_order: 31
readme_order: 1
readme: |
  [`BdiEquitiesGreatestDownsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/equities_greatest_downsides/) — as maiores baixas do pregão no mercado à vista (`InCashMarketBiggestLow`).
---

# **Mercado à vista, maiores baixas — BDI**

Leitura das **maiores baixas do pregão no mercado à vista** (tabela `InCashMarketBiggestLow` da
B3), publicada no Boletim Diário do Pregão: uma linha por ativo, com o preço e a oscilação do dia.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiEquitiesGreatestDownsidesReader` baixa a tabela do pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com o
ticker, o código de especificação, o preço em R$ e a oscilação em %.

A tabela tem **dez linhas** e cabe em **uma página** (`pageCount` 1). Pedir a página 2 não
encerra a leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ lê só a primeira.

É um **contrato de coluna completa**: as 4 colunas da fonte são fixadas em ordem
(`bool_full_column=True`). A B3 não publica glossário para esta tabela: o **layout inferido do
payload ao vivo** (10/12/2026) é o contrato. Cada linha traz ainda um 5º valor sem coluna, sempre
nulo, que o _reader_ descarta. Os nomes de campo são mantidos como a fonte envia, inclusive
`OscillationDesc`.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Ticker ("Ação"); **chave única**. |
| `COD` | `str` | Código de especificação ("Código"), por exemplo `ON NM`, `DRN`, `CI`. |
| `PRICE` | `Decimal` | Preço, em R$ ("Preço (R$)"). |
| `OSCILLATION_DESC` | `Decimal` | Oscilação do dia, em % ("Oscilação (%)"); negativa. |

Nenhuma coluna da fonte vem toda nula nos pregões conferidos. O 5º valor, sem nome, é sempre nulo
e é descartado.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiEquitiesGreatestDownsidesReader

df = BdiEquitiesGreatestDownsidesReader(date(2026, 12, 10)).read()
print(df[["TCKR_SYMB", "PRICE", "OSCILLATION_DESC"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiEquitiesGreatestDownsidesReader(
    date(2026, 12, 10), path_raw=Path("/data/bronze/b3")
).read()
```
