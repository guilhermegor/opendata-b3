---
nav: Registro de renda fixa
nav_order: 12
readme_order: 14
readme: |
  [`BdiRegisterReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/register/) — o registro de instrumentos de renda fixa de balcão (`Register`).
---

# **Registro de renda fixa — BDI**

Leitura do registro de instrumentos de renda fixa de balcão (tabela `Register` da B3), publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiRegisterReader` baixa a tabela do pregão (19 linhas em 07/12/2026), valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame`. Uma página só: o
_reader_ não usa `?sort=`. Um pregão sem dados (feriado ou fim de semana) devolve um `DataFrame`
vazio, com as colunas do contrato.

É um **contrato de coluna completa** (`bool_full_column=True`): uma coluna **ausente** vira
`ContractError` na leitura; uma coluna **acrescentada** pela B3 não gera erro e chega ao
`DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o valor como a fonte enviou, sem tipo declarado.
Documento: Glossário _Registro (Balcão)_ (30/06/2026); os nomes e rótulos conferem com os metadados
da API, capturados em 2026-12-08.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | |
| `TCKR_SYMB` | `string` | tipo do instrumento, não um _ticker_ |
| `QUANTITY_INSTRUMENT` | `Int64` | |
| `REGISTER_VOLUME` | `Decimal` | |

Uma linha por tipo de instrumento (`DIM`, `RDB`, `CCI`, …). `TCKR_SYMB` é o campo `TckrSymb` da API, mantido com o nome da fonte: o valor é um tipo de instrumento, não um _ticker_. `REGISTER_VOLUME` chega inteiro ou decimal na mesma coluna e a API o declara inteiro mesmo com centavos; é `Decimal` exato.

!!! note "Divergências entre o documento e a fonte"
    O glossário chama os dois últimos campos de "campo alfanumérico", mas a fonte envia números; diz também que o arquivo é CSV (D-1), e a tabela BDI é JSON. Nomes, ordem e significado casam 1:1.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiRegisterReader

df = BdiRegisterReader(date(2026, 12, 7)).read()
```

`date_ref` é **obrigatório**: o endpoint do BDI é endereçado por data.
