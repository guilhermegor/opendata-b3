---
nav: Opções flexíveis
nav_order: 14
readme_order: 23
readme: |
  [`BdiFlexibleOptionsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/flexible_options/) — as opções flexíveis de balcão: negócios, volume em R$, prêmio médio e preço de exercício médio por série (`FlexibleOptions`).
---

# **Opções flexíveis — BDI**

Leitura das **opções flexíveis de balcão** (tabela `FlexibleOptions` da B3), publicadas no Boletim
Diário do Mercado, na classificação _Derivativos de balcão_: por série de opção, o número de
negócios, o volume em reais, o prêmio médio e o preço de exercício médio.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiFlexibleOptionsReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com **uma linha por
série** negociada no pregão (código, tipo de opção, descrição e vencimento).

!!! warning "Não existe documento de colunas da B3 para esta tabela"
    A descrição que a própria API devolve aponta para o _Glossário do BDI_
    (`Glossario do BDI_v3.pdf`, o _Glossário Derivativos de balcão_ dos Dados Públicos,
    05/10/2023). Esse documento só explica como o volume financeiro é calculado (para opções,
    quantidade remanescente vezes preço de exercício, convertido pela cotação de D-1 quando o ativo
    é em moeda estrangeira) e não lista colunas. O **layout foi inferido da resposta real**: a
    própria API declara o nome do campo e o rótulo de cada coluna. Quando a B3 publicar um
    glossário com colunas, ele deve ser conferido contra esta página.

O _reader_ é **paginado até a página vazia** e envia `?sort=` com os oito campos. Medido entre
19/11/2026 e 09/12/2026: de 806 a 1 172 linhas por pregão (12 324 no total em 13 pregões), então
os pregões acima de mil linhas ocupam duas páginas. A B3 ordena só pelo código e o código se repete
entre vencimentos, de modo que, sem ordenação completa, a fronteira de página pode repetir uma
linha e perder outra. Com o `?sort=`, duas leituras de 30/11/2026 devolvem as mesmas linhas, na
mesma ordem, e a chave (`TckrSymb`, `OptionType`, `OptionNeg`, `DueDate`) é única nos três
pregões conferidos (27/11, 30/11 e 09/12/2026). O serviço só guarda os últimos 21 dias (`limitDate` `D-21`). Um pregão sem dados
(feriado 20/11/2026, fim de semana 05/12/2026) devolve um `DataFrame` vazio, com as colunas do
contrato.

É um **contrato de coluna completa**: as 8 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado.

| Coluna | Tipo | Rótulo da fonte | Observação |
|--------|------|-----------------|-----------|
| `TCKR_SYMB` | `str` | Código IF | Ticker listado (`ABEV3`) ou código de série da B3 (`OFC`, `FBC`). |
| `OPTION_TYPE` | `str` | Tipo de opção | `Compra` (call) ou `Venda` (put). |
| `OPTION_NEG` | `str` | Opção | Descrição do contrato, p. ex. `Opção Flexível de Compra de Ações e Units`. |
| `DUE_DATE` | `date` | Vencimento | Vem como timestamp ISO à meia-noite; vira `datetime.date`. |
| `NMBR_BUSINESSES` | `Int64` | Número de negócios | Contagem de negócios da série no pregão. |
| `NATIONAL_VOL` | `Decimal` | Volume (R$) | Volume financeiro em reais, exato. |
| `AVRG_PREMIUM` | `Decimal` | Prêmio médio (R$) | Valor médio pago pelos compradores, exato. |
| `AVRG_PRICE` | `Decimal` | Preço exercício médio (R$) | Preço médio de exercício, exato. |

### O que vale em todos os pregões lidos

- **Nenhuma coluna é inteiramente nula** nas 12 324 linhas lidas (19/11 a 09/12/2026).
- **Cada linha vem uma posição mais larga que o cabeçalho** (nove valores para oito colunas), e a
  nona é sempre `null`. Como a resposta é posicional, ela não tem nome; o _reader_ a descarta só
  quando está nula, e uma linha com valor nessa posição vira `ValueError`.
- Os preços chegam com até sete casas decimais (`791.4593137`). Eles são `Decimal`, lidos do texto
  da fonte sem passar por `float`, e ficam na escala da própria B3: este _reader_ não escolhe
  precisão.
- A tabela não traz a data do pregão: ela é a que você pediu, e a coluna `url` da proveniência
  guarda a data da requisição.
- Segunda-feira 23/11/2026 voltou vazia, sem ser feriado nem fim de semana; é o que a fonte serve,
  e o _reader_ a devolve como um `DataFrame` vazio.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiFlexibleOptionsReader

df = BdiFlexibleOptionsReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "OPTION_TYPE", "DUE_DATE", "NATIONAL_VOL", "AVRG_PREMIUM"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Só há dados dentro da janela do serviço (os últimos 21 dias); para um feriado ou
fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiFlexibleOptionsReader(date(2026, 12, 9), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
