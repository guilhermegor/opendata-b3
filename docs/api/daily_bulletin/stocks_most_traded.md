---
nav: Ações mais negociadas à vista
nav_order: 29
readme_order: 26
readme: |
  [`BdiStocksMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_most_traded/) — as ações mais negociadas no mercado à vista (`InCash`).
---

# **Ações mais negociadas à vista — BDI**

Leitura de os ativos de maior volume do pregão no mercado à vista (tabela `InCash` da B3, "Ações mais negociadas - à vista"), publicada no Boletim Diário
do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiStocksMostTradedReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os **tipos declarados**
e devolve um `DataFrame`. A tabela veio com **5 linhas em 18 sessões e 6 em 01/12/2026**: não presuma um
tamanho fixo. Ela cabe em **uma página** (`pageCount` 1); pedir a página 2
devolve de novo a página 1, por isso o _reader_ lê só a primeira. A tabela não tem coluna de data:
o pregão é o `date_ref` pedido.

A B3 não publica documento para esta tabela: o **layout inferido do payload ao vivo** (19 sessões,
de 27/11 a 23/12/2026) é o contrato. Cada linha traz um 5º valor sem coluna, nulo em todas as
sessões medidas, que o _reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Ticker ("Ação"); sem repetição nas 19 sessões medidas. |
| `COD` | `str` | Código de especificação ("Código"), por exemplo `PN      N1`, `CI`. |
| `VLM_TRADED_DAY` | `Decimal` | Volume em **milhares de reais** ("Volume (R$) mil"). |
| `PARTICIPATION` | `Decimal` | Participação, em % ("Participação (%)"). |

Peculiaridades medidas:

- Apesar do rótulo "Ações", aparecem também o ETF `BOVA11` e, em 16/12/2026, `IBOV11`
  (`COD` `IBO/`).
- As linhas vieram em ordem decrescente de `VLM_TRADED_DAY` em 18 sessões, mas **não em
  01/12/2026**. Ordene no consumidor.
- A B3 não diz sobre qual total é a participação. `VLM_TRADED_DAY / PARTICIPATION` dá o
  mesmo total em todas as linhas de cada sessão, exceto na 6ª linha de 01/12/2026.
- Há valores com resíduo de ponto flutuante da própria fonte (por exemplo
  `1636192.8767000001`), mantidos como publicados.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiStocksMostTradedReader

df = BdiStocksMostTradedReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "VLM_TRADED_DAY", "PARTICIPATION"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiStocksMostTradedReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
