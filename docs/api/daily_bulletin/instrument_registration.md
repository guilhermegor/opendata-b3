---
nav: Cadastro de instrumentos
nav_order: 27
readme_order: 29
readme: |
  [`BdiInstrumentRegistrationReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/instrument_registration/) — o cadastro dos instrumentos de renda fixa de balcão (`InstrumentRegistration`).
---

# **Cadastro de instrumentos (Balcão) — BDI**

Leitura do cadastro dos instrumentos de renda fixa de balcão (tabela `InstrumentRegistration` da
B3), publicado no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiInstrumentRegistrationReader` baixa a tabela de um pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com
**uma linha por instrumento**: emissor, tipo de instrumento, indexador, taxa adicional, vencimento,
quantidade emitida, preço unitário de emissão e o tipo de oferta.

É um **contrato de coluna completa**: as 18 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. O layout é o glossário oficial _Cadastro de
instrumentos (Balcão)_ (versão de 20/08/2025), conferido contra respostas **ao vivo** de sete
pregões (12/11 a 07/12/2026): glossário e fonte trazem os mesmos 18 campos, na mesma ordem e com o
mesmo significado. A fonte envia uma posição a mais por linha que o cabeçalho, sempre `null`; o
_reader_ a descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `DT_REF` | `date` | Data de referência: o pregão pedido. |
| `TCKR_SYMB` | `string` | Código IF, único por linha. |
| `ISIN` | `string` | Código ISIN; `NA` quando o instrumento não tem. |
| `ISSUER` | `string` | Nome do emissor. |
| `INSTRUMENT_TYPE` | `string` | Tipo de instrumento (`CRI`, `CFF`, `COE`, `LIG`, `CDCA`…). |
| `ENCOURAGED` | `string` | `True` ou `False`: incentivo fiscal da Lei 12.431. |
| `SERIAL_NUMBER` | `string` | Número de série, **texto** (ver abaixo). |
| `ISSUE_NUMBER` | `Int64` | Número de emissão; `NA` quando não há. |
| `INDEXER` | `string` | Indexador, com a grafia da fonte. |
| `INDEXER_PERCENTAGE` | `Decimal` | Percentual do indexador (`102.5` é 102,5%); `NA` sem indexador. |
| `ADDITIONAL_FEE` | `Decimal` | Taxa adicional; `NA` quando não há. |
| `CALCULATION_BASIS` | `Int64` | Base de cálculo (`252`, `360` ou `365`); `NA` quando não se aplica. |
| `MATURITY` | `date` | Vencimento. |
| `QUANTITY_ISSUED` | `Decimal` | Quantidade emitida, exata (até quatro casas). |
| `UNIT_PRICE` | `Decimal` | Preço unitário de emissão, exato (até seis casas). |
| `EFFORT` | `string` | `True` ou `False`: esforço restrito. |
| `ISSUE_TYPE` | `string` | `PUBLICA` ou `PRIVADA`. |
| `OFFERT` | `string` | Rito da oferta: `AUTOMATICO`, ou `-` quando não há. |

### Paginado de verdade, e pesado

A tabela tem **uma linha por instrumento**, não por pregão. Em 07/12/2026 foram 270 485 linhas em
271 páginas de 1 000, seguidas de uma página vazia, então `int_max_pages` é `None`. **Cada página
repete a lista de _tickers_ do pregão inteiro** (cerca de 3,9 MB por página), de modo que ler um
pregão baixa da ordem de um gigabyte. A resposta traz `pageCount`, mas o _reader_ lê até a página vazia, como manda a base.

A B3 não ordena a tabela por padrão. O _reader_ pede `?sort=TckrSymb`: em 07/12/2026 os 270 485
_tickers_ eram distintos, então o _ticker_ identifica uma linha e a fronteira entre páginas fica
estável.

O volume varia de pregão para pregão, e nem todo pregão é completo. Contagens medidas:

| Pregão | Linhas |
|--------|-------:|
| 09/11/2026 | cerca de 60 000 |
| 12/11/2026 | 272 512 |
| 17/11/2026 | 10 000 |
| 25/11/2026 | 271 170 |
| 26/11/2026 | 271 044 |
| 01/12/2026 | 270 632 |
| 07/12/2026 | 270 485 |

Medido em 08/12/2026, a tabela **não tem dados anteriores a 09/11/2026** (06/11 e as datas
anteriores testadas voltam vazias), e a resposta traz `limitDate` vazio, sem declarar a janela.
Também voltaram vazios 20/11/2026 (feriado), os fins de semana e **04/12/2026**, uma sexta-feira
sem feriado conhecido. Um pregão sem dados devolve um `DataFrame` vazio, com as colunas
do contrato. A fonte respondeu `500` de forma intermitente em algumas das requisições feitas na
investigação; a política de repetição do _reader_ cuida disso.

### Onde o glossário e a fonte diferem

Nenhuma diferença de campos, ordem, significado, unidade ou escala. Diferem só a grafia e o tipo de
alguns valores, e o _reader_ publica o que a fonte envia:

- **Número de série** é "numérico" no glossário, mas a fonte envia texto, com zeros à esquerda
  (`0160`); como número viraria `160` e fundiria séries diferentes. Fica `string`.
- **Indexador**: a fonte envia `PREFIXADO`, `SEM REMUNERACAO`, `Sem Indice` e `IPCA VCP`, e o
  glossário lista "Prefixado", "Sem remuneração", "Sem índice" e "IPCA - VCP". A grafia, a caixa e
  os acentos variam na própria fonte; compare sem diferenciar caixa nem acentos.
- **Tipo de emissão** chega sem acento (`PUBLICA`, `PRIVADA`), e **indicador de oferta** chega
  como `AUTOMATICO`; onde o glossário prevê campo em branco, a fonte envia `-`.
- Os campos "em branco" do glossário (ISIN, número de emissão, percentual do indexador, taxa
  adicional, base de cálculo) chegam como `null` e viram valor ausente, nunca `0`.
- Os indicadores `ENCOURAGED` e `EFFORT` chegam como o texto `True`/`False` e ficam assim.
- A data de referência (`DT_REF`) é igual ao pregão pedido, embora o glossário diga que o arquivo
  traz o dia anterior.

### Colunas nulas

Nenhuma coluna é inteiramente nula nas 11 000 linhas lidas de seis pregões. Dentro de um tipo de
instrumento, porém, há colunas sempre nulas nas linhas lidas: `INDEXER_PERCENTAGE`,
`ADDITIONAL_FEE` e `CALCULATION_BASIS` nos `CFF` (fundos fechados, sempre `Sem Indice`); `ISIN`,
`ISSUE_NUMBER` e `ADDITIONAL_FEE` nos `COE`; `ISIN` e `ISSUE_NUMBER` nos `LIG`. Isso é do cadastro,
não de uma falha de leitura. As páginas lidas cobriram só `CRI`, `CFF`, `COE`, `LIG` e `CDCA`, de
modo que o comportamento dos demais tipos do glossário (`DEB`, `LF`, `NC`, `CPR`…) não foi medido.

Um vencimento pode estar muito à frente (`2999-01-23`): é uma data válida e fica como enviada.

Todo valor com parte fracionária é `Decimal` exato, na escala da fonte; números inteiros que a
fonte envia no lugar de decimais também são mantidos exatos.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiInstrumentRegistrationReader

df = BdiInstrumentRegistrationReader(date(2026, 12, 7)).read()
print(df[["TCKR_SYMB", "INSTRUMENT_TYPE", "INDEXER", "MATURITY", "UNIT_PRICE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um dia sem publicação o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiInstrumentRegistrationReader(date(2026, 12, 7), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```

Com `path_raw`, as 272 páginas brutas ficam no disco: planeje o espaço.
