---
nav: Derivativos de balcão, registro sem CCP
nav_order: 11
readme_order: 13
readme: |
  [`BdiOtcRegistrationWccpReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/otc_registration_wccp/) — o registro diário de derivativos de balcão sem CCP (`OTCRegistrationWCCP`).
---

# **Derivativos de balcão, registro sem CCP — BDI**

Leitura do registro diário de derivativos de balcão sem CCP (tabela `OTCRegistrationWCCP` da B3), publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiOtcRegistrationWccpReader` baixa a tabela do pregão (4 linhas por pregão), valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame`. Uma página só: o
_reader_ não usa `?sort=`. Um pregão sem dados (feriado ou fim de semana) devolve um `DataFrame`
vazio, com as colunas do contrato.

É um **contrato de coluna completa** (`bool_full_column=True`): uma coluna **ausente** vira
`ContractError` na leitura; uma coluna **acrescentada** pela B3 não gera erro e chega ao
`DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o valor como a fonte enviou, sem tipo declarado.
Documento: Derivativos de Balcão (BDI); os nomes e rótulos conferem com os metadados da API,
capturados em 2026-12-08.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `string` | tipo do instrumento, não um _ticker_ |
| `TRAD_QTY` | `Int64` | |
| `FINANCIAL_VOL` | `Decimal` | |

Quatro linhas por pregão (`BOX`, `Opção Flexível`, `Swap`, `Termo`): movimento diário registrado sem CCP. Zero é valor válido.

!!! note "Divergências entre o documento e a fonte"
    O glossário só define duas medidas e não traz lista de colunas; os nomes vêm dos metadados da API.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiOtcRegistrationWccpReader

df = BdiOtcRegistrationWccpReader(date(2026, 12, 7)).read()
```

`date_ref` é **obrigatório**: o endpoint do BDI é endereçado por data.
