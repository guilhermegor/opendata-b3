---
nav: Ações custodiadas do programa de ADR
nav_order: 5
readme_order: 7
readme: |
  [`BdiClearingAdrCustodyReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/clearing_adr_custody/) — as ações custodiadas do programa de ADR, por empresa e espécie (`Custody`).
---

# **Ações custodiadas do programa de ADR — BDI**

Leitura da tabela de **ações em custódia para o programa de ADR** (tabela `Custody` da B3, grupo
_Clearing e depositária_), publicada no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiClearingAdrCustodyReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma linha por
empresa e espécie de ação, com a quantidade de ações custodiada.

O endpoint devolve o pregão inteiro em **uma página** (64 linhas em 09/12/2026, 65 em
04/12/2026). `TCKR_SYMB` e `TYPE` identificam uma linha.

A B3 **não publica glossário** para esta tabela: o layout foi **inferido do _payload_ ao vivo**. É
um **contrato de coluna completa** (`bool_full_column=True`): uma coluna **ausente** vira
`ContractError` na leitura; uma coluna **acrescentada** pela B3 não gera erro e chega ao
`DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o valor como a fonte enviou, sem tipo declarado.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Empresa (a tabela da B3 a rotula _Empresa_; o nome do campo na fonte é mantido). |
| `TYPE` | `str` | Espécie da ação, como enviada (`ON`, `ON      NM`, `PNC ATZ NM`…). |
| `QTY_STOCKS` | `Int64` | Quantidade de ações. |

A fonte envia uma quarta posição por linha, sem nome de coluna e sempre nula; o _reader_ a
descarta e falha se ela algum dia trouxer um valor.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiClearingAdrCustodyReader

df = BdiClearingAdrCustodyReader(date(2026, 12, 9)).read()
print(df.sort_values("QTY_STOCKS", ascending=False).head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiClearingAdrCustodyReader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
