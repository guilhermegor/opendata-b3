---
nav: Ações do IBOVESPA, maiores altas
nav_order: 18
readme_order: 28
readme: |
  [`BdiIndexesIbovGreatestUpsidesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_ibov_greatest_upsides/) — as maiores altas entre as ações do IBOVESPA (`IbovespaStockBiggestHighs`).
---

# **Ações do IBOVESPA, maiores altas — BDI**

Leitura de as maiores altas do pregão entre as ações do IBOVESPA (tabela `IbovespaStockBiggestHighs` da B3, "Ações do IBOVESPA - maiores altas"), publicada no Boletim Diário
do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiIndexesIbovGreatestUpsidesReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os **tipos declarados**
e devolve um `DataFrame`. A tabela veio com **10 linhas nas 19 sessões**; a B3 não documenta esse tamanho. Ela cabe em **uma página** (`pageCount` 1); pedir a página 2
devolve de novo a página 1, por isso o _reader_ lê só a primeira. A tabela não tem coluna de data:
o pregão é o `date_ref` pedido.

A B3 não publica documento para esta tabela: o **layout inferido do payload ao vivo** (19 sessões,
de 27/11 a 23/12/2026) é o contrato. Cada linha traz um 5º valor sem coluna, nulo em todas as
sessões medidas, que o _reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Ticker ("Ação"); sem repetição nas 19 sessões medidas. |
| `COD` | `str` | Código de especificação ("Código"), por exemplo `PN      N1`, `UNT`. |
| `PRICE` | `Decimal` | Preço, em R$ ("Preço (R$)"). |
| `OSCILLATION` | `Decimal` | Oscilação, em % ("Oscilação (%)"); **pode ser negativa**. |

Peculiaridades medidas:

- Apesar do rótulo, há **oscilações negativas**: 5 linhas em 01/12/2026 e 2 em
  10/12/2026. Filtre `OSCILLATION > 0` se quiser só altas.
- As linhas vieram em ordem **crescente** de `OSCILLATION` nas 19 sessões: a maior alta é a
  última. Ordene no consumidor.
- `OSCILLATION` variou de -0,63 a 14,82 nas 19 sessões.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiIndexesIbovGreatestUpsidesReader

df = BdiIndexesIbovGreatestUpsidesReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "PRICE", "OSCILLATION"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiIndexesIbovGreatestUpsidesReader(
    date(2026, 12, 22), path_raw=Path("/data/bronze/b3")
).read()
```
