---
nav: Ações do IBOVESPA, maiores baixas
nav_order: 18
readme_order: 28
readme: |
  [`BdiIndexesIbovGreatestDownsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_ibov_greatest_downsides/) — as maiores baixas entre as ações do IBOVESPA (`IbovespaStockBiggestLow`).
---

# **Ações do IBOVESPA, maiores baixas — BDI**

Leitura de as maiores baixas do pregão entre as ações do IBOVESPA (tabela `IbovespaStockBiggestLow` da B3, "Ações do IBOVESPA - maiores baixas"), publicada no Boletim Diário
do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiIndexesIbovGreatestDownsidesReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os **tipos declarados**
e devolve um `DataFrame`. A tabela veio com **10 linhas em 18 sessões e 7 em 21/12/2026**: não presuma um
tamanho fixo. Ela cabe em **uma página** (`pageCount` 1); pedir a página 2
devolve de novo a página 1, por isso o _reader_ lê só a primeira. A tabela não tem coluna de data:
o pregão é o `date_ref` pedido.

A B3 não publica documento para esta tabela: o **layout inferido do payload ao vivo** (19 sessões,
de 27/11 a 23/12/2026) é o contrato. Cada linha traz um 5º valor sem coluna, nulo em todas as
sessões medidas, que o _reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Ticker ("Ação"); sem repetição nas 19 sessões medidas. |
| `COD` | `str` | Código de especificação ("Código"), por exemplo `ON      NM`, `UNT`. |
| `PRICE` | `Decimal` | Preço, em R$ ("Preço (R$)"). |
| `OSCILLATION_DESC` | `Decimal` | Oscilação, em % ("Oscilação (%)"). |

Peculiaridades medidas:

- As linhas vieram em ordem **crescente** de `OSCILLATION_DESC` nas 19 sessões (a maior
  baixa primeiro).
- `OSCILLATION_DESC` variou de -12,6 a -0,05 nas 19 sessões.
- O nome `OscillationDesc` é o da fonte; a tabela irmã de altas usa `Oscillation`.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiIndexesIbovGreatestDownsidesReader

df = BdiIndexesIbovGreatestDownsidesReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "PRICE", "OSCILLATION_DESC"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiIndexesIbovGreatestDownsidesReader(
    date(2026, 12, 22), path_raw=Path("/data/bronze/b3")
).read()
```
