---
nav: Quadro analítico das posições em aberto
nav_order: 5
readme_order: 7
readme: |
  [`BdiAnalyticalFrameworkReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/analytical_framework/) — o quadro analítico das posições em aberto dos derivativos de bolsa: por mercado e ativo, os contratos em aberto e o valor de referência em mil reais (`AnalyticalFramework2`).
---

# **Quadro analítico das posições em aberto — BDI**

Leitura do quadro analítico das posições em aberto dos derivativos de bolsa: por mercado e ativo, os contratos em aberto e o valor de referência em mil reais (tabela `AnalyticalFramework2` da B3), publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiAnalyticalFrameworkReader` baixa a tabela do pregão (469 linhas em 07/12/2026, em uma página), valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame`. Uma página só: o
_reader_ não usa `?sort=`. Um pregão sem dados (feriado ou fim de semana) devolve um `DataFrame`
vazio, com as colunas do contrato.

É um **contrato de coluna completa** (`bool_full_column=True`): uma coluna **ausente** vira
`ContractError` na leitura; uma coluna **acrescentada** pela B3 não gera erro e chega ao
`DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o valor como a fonte enviou, sem tipo declarado.
Documento: Glossário _Quadro Analítico BDI_ (01/07/2026); os nomes e rótulos conferem com os
metadados da API, capturados em 2026-12-08.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `DATE_REF` | `date` | |
| `TCKR_SYMB` | `string` | mercado, não um _ticker_ |
| `ASST` | `string` | |
| `TIPO` | `string` | |
| `OPN_INTRST` | `Int64` | |
| `REF_VALUE` | `Decimal` | |

`TCKR_SYMB` é o campo `TckrSymb` da API, mantido com o nome da fonte; traz o texto do **mercado** ("Dólar da Nova Zelândia - futuro", que o glossário chama de _Mercado_), não um _ticker_. `TIPO` é o único campo da API em minúsculas e traz valores em inglês (`INTEREST RATE`, `FX RATE`). `REF_VALUE` é o valor de referência em **mil R$**.

!!! note "Divergências entre o documento e a fonte"
    O glossário lista 4 campos (Mercado, Ativo, Contratos em aberto, Valor de referência); a API entrega também `DateRef` e `tipo`, ausentes do glossário. O texto da API para a tabela aponta para outro PDF (Cadastro de balcão), que não é o contrato.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiAnalyticalFrameworkReader

df = BdiAnalyticalFrameworkReader(date(2026, 12, 7)).read()
```

`date_ref` é **obrigatório**: o endpoint do BDI é endereçado por data.
