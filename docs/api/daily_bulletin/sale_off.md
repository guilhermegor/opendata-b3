---
nav: Liquidação de renda fixa
nav_order: 20
readme_order: 16
readme: |
  [`BdiSaleOffReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/sale_off/) — a liquidação de renda fixa de balcão (`SaleOff`).
---

# **Liquidação de renda fixa — BDI**

Leitura da **liquidação** de renda fixa de balcão (tabela `SaleOff` da B3), publicada no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A tabela traz a quantidade e o volume financeiro liquidados em cada pregão, por tipo de
instrumento, tipo de operação e modalidade de liquidação. `BdiSaleOffReader` baixa a tabela do
pregão, valida o **contrato** de colunas, aplica os **tipos declarados** e devolve um `DataFrame`.

Uma página basta: a tabela tem de 44 a 50 linhas por pregão (701 linhas nos 16 pregões de
16/11 a 07/12/2026). Um feriado ou fim de semana devolve um `DataFrame` vazio, com as colunas do
contrato.

É um **contrato de coluna completa** (`bool_full_column=True`): uma coluna **ausente** vira
`ContractError` na leitura; uma coluna **acrescentada** pela B3 não gera erro e chega ao
`DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o valor como a fonte enviou, sem tipo declarado. O
layout é o glossário oficial _Liquidação (Balcão)_ (20/08/2025), conferido contra respostas **ao
vivo** de 07/12/2026.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Coluna oculta da fonte; repete `DT_REF`. |
| `DT_REF` | `date` | Data de referência. |
| `TCKR_SYMB` | `string` | Tipo de instrumento (`CDCA`, `CRI`, `LF`, …), no campo `TckrSymb` da fonte. |
| `REF_DT` | `date` | Data da operação (campo `RefDt` da fonte). |
| `OPERATION_TYPE` | `string` | Tipo de operação (`COMPRA/VENDA DEFINITIVA/CESSAO`, …). |
| `SETTLEMENT_METHOD` | `string` | Modalidade (`BRUTA_LIQUIDANTE`, `SEM MODALIDADE`). |
| `QUANTITY` | `Decimal` | Quantidade liquidada. |
| `VOLUME` | `Decimal` | Volume financeiro liquidado, em reais. |

!!! note "Nomes da fonte"
    `TckrSymb` guarda aqui um **tipo** de instrumento (`CDCA`), não um _ticker_, e `RefDt` é a data da
    operação; os nomes da fonte são mantidos (`TCKR_SYMB`, `REF_DT`), sem tradução.

!!! note "Diferenças em relação ao glossário"
    O glossário tem sete campos e a fonte envia oito (a data de referência aparece duas vezes, uma
    oculta). A fonte põe o instrumento **antes** da data da operação, ao contrário do glossário; a
    ordem da fonte é mantida. As modalidades chegam como `BRUTA_LIQUIDANTE` e `SEM MODALIDADE`, e o
    glossário as escreve `Bruta_Liquidante` e `Sem Modalidade`; os valores são devolvidos como vêm.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSaleOffReader

df = BdiSaleOffReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um feriado ou fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiSaleOffReader(date(2026, 12, 7), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
