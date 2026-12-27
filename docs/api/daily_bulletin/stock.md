---
nav: Estoque de renda fixa
nav_order: 19
readme_order: 15
readme: |
  [`BdiStockReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stock/) — o estoque dos instrumentos de renda fixa de balcão registrados na B3 (`Stock`).
---

# **Estoque de renda fixa — BDI**

Leitura do **estoque** dos instrumentos de renda fixa de balcão registrados na B3 (tabela `Stock`
da B3), publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A tabela traz, de forma consolidada, o volume em estoque na plataforma de registro e depositária
(NoMe) de cada tipo de instrumento de renda fixa — CDB, LCA, LCI, CRI, CRA, debêntures e outros.
`BdiStockReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os **tipos
declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com **uma linha por tipo de
instrumento**.

A tabela nunca se aproxima de uma página cheia: o universo é de cerca de quarenta tipos
(12 linhas nas sessões de dezembro de 2025, 41 a 44 de março a dezembro de 2026, nenhuma
duplicada), então o _reader_ pede só a primeira página e não usa `?sort=`. Um pregão sem dados — um
feriado ou fim de semana — devolve um `DataFrame` vazio, com as colunas do contrato.

É um **contrato de coluna completa**: as 9 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. O layout é o glossário oficial _Estoque (Balcão)_
(13/08/2026), conferido contra respostas **ao vivo** de 13 pregões, de 01/12/2025 a 07/12/2026: os
dois trazem os mesmos oito campos, na mesma ordem e com o mesmo significado. A fonte envia, além
deles, uma segunda coluna de data oculta (`DT_REF`), que o glossário não cita e que repete `RPT_DT`
em todas as linhas lidas.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data de referência das informações de estoque. |
| `DT_REF` | `date` | Coluna oculta da fonte; repete `RPT_DT`. |
| `INSTRUMENT_TYPE` | `string` | Tipo de instrumento financeiro (`CDB`, `LCA`, `CRI`, …); `TckrSymb` na fonte. |
| `QUANTITY_ISSUED` | `Decimal` | Quantidade total emitida para o tipo. |
| `QUANTITY_MARKET` | `Decimal` | Quantidade em mercado: depositada menos a que está em tesouraria. |
| `QUANTITY_DEPOSITED` | `Decimal` | Quantidade total depositada para o tipo. |
| `VOLUME_MARKET` | `Decimal` | Volume financeiro em mercado, em reais. |
| `VOLUME_DEPOSITED` | `Decimal` | Volume financeiro depositado, em reais. |
| `QUANTITY_INSTRUMENT` | `Int64` | Número de instrumentos (títulos ou contratos) emitidos. |

!!! warning "A API publica o tipo de instrumento como `TckrSymb`"
    O campo da API que traz o _Instrumento Financeiro_ chama-se `TckrSymb`, mas o valor é um
    **tipo** de instrumento (`CDB`), não um _ticker_. Publicá-lo assim criaria uma coluna
    `TCKR_SYMB` que, junto com os _tickers_ do resto da biblioteca, casaria sem erro e sem
    resultado. O _reader_ renomeia o campo para `INSTRUMENT_TYPE`, o termo em inglês do glossário
    (_Instrument type_).

### Códigos não documentados

A fonte envia cinco códigos de `INSTRUMENT_TYPE` que o glossário não define: `DIRG`, `DIRP`,
`IECI`, `IECP` e `LCD`. O _reader_ os devolve exatamente como vêm, sem rótulo nem descrição, para
não atribuir a eles um significado que a B3 não publica. Trate-os como não documentados.

### Valores ausentes

Nenhuma coluna é inteiramente nula em todo pregão, mas há ausências que o consumidor deve esperar,
todas `NA` e nunca `0`:

- `QUANTITY_INSTRUMENT` é nula em **pregões inteiros**: em 6 dos 13 pregões lidos (01/12,
  10/12 e 11/12/2025; 03/12, 04/12 e 07/12/2026) e preenchida em todos os de 10/03 a 15/10/2026. A coluna
  entrou no glossário em dezembro de 2025. Por isso ela não é exigida como preenchida, e um
  pregão recente pode vir com a coluna toda nula.
- `VOLUME_MARKET` e `VOLUME_DEPOSITED` são nulos para `CDAWA`, em todos os pregões lidos: o glossário
  explica que o instrumento representa apenas o produto armazenado e não tem valor financeiro.
- `QUANTITY_ISSUED` é nula para `CFA` em todos os pregões lidos.

### Tipos numéricos

O glossário classifica as quantidades e os volumes como "campo numérico" e a data como
`DD/MM/AAAA`; a fonte envia números JSON e _timestamps_ ISO, tipados como número e data. As
quantidades de alguns tipos têm parte fracionária (`CFF`, `CFA` e `FDS`, por exemplo
`84307564541.1`), então as três quantidades e os dois volumes são `Decimal` exato, na escala da
fonte; o `float64` não representaria esses valores. `QUANTITY_INSTRUMENT` é uma contagem inteira.

!!! note "Quantidades não se comparam entre tipos"
    O glossário avisa que a quantidade é a soma das unidades dos ativos vigentes, e que a unidade
    varia com a política de emissão. Nas leituras, o volume por unidade em mercado vai de cerca de
    R$ 0,01 (`RDB`, `LC`) a bilhões de reais (`IECI`, `IECP`). Para o tamanho real do estoque, use
    os volumes e `QUANTITY_INSTRUMENT`.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiStockReader

df = BdiStockReader(date(2026, 12, 4)).read()
print(df[["INSTRUMENT_TYPE", "VOLUME_MARKET", "VOLUME_DEPOSITED"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". A B3 publica o estoque do dia anterior na abertura do dia. Para um feriado ou fim
de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiStockReader(date(2026, 12, 4), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
