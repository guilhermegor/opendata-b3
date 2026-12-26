---
nav: Termo eletrônico
nav_order: 15
readme_order: 24
readme: |
  [`BdiEletronicTermReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/eletronic_term/) — o termo eletrônico de câmbio: negócios e volume em R$ e US$ por vencimento (`EletronicTerm`).
---

# **Termo eletrônico — BDI**

Leitura do **termo eletrônico de câmbio** (tabela `EletronicTerm` da B3), publicado no Boletim
Diário do Mercado, na classificação _Derivativos de balcão_: por vencimento, o número de negócios
e o volume em reais e em dólares.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiEletronicTermReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com **uma linha por
vencimento** negociado no pregão.

!!! warning "Não existe documento de colunas da B3 para esta tabela"
    O único documento da B3 que a menciona é o _Glossário Derivativos de balcão_ (Dados Públicos,
    05/10/2023), que explica como o volume do termo é calculado (valor base remanescente vezes a
    taxa a termo, convertido pela cotação de D-1 quando o ativo é em moeda estrangeira), mas não
    lista colunas. O **layout foi inferido da resposta real**: a própria API declara o nome do
    campo e o rótulo de cada coluna. Quando a B3 publicar um glossário com colunas, ele deve ser
    conferido contra esta página.

O _reader_ é **paginado até a página vazia** e envia `?sort=` com os cinco campos, porque o
campo `TckrSymb` é constante e não desempata linhas. Medido entre 13/11/2026 e 09/12/2026: de
zero a cinco linhas por pregão (32 no total), a página 2 vem vazia, e o `?sort=` devolve as mesmas
linhas, na mesma ordem, que a leitura sem ele (27/11/2026). O serviço só guarda os últimos 21 pregões
(`limitDate` `D-21`; a unidade é dia útil, não dia corrido: as leituras de 13/11 a 09/12 contam 27 dias
corridos e ainda estão dentro da janela). Um pregão sem dados (feriado 20/11/2026, fim de semana 05/12/2026) devolve um
`DataFrame` vazio, com as colunas do contrato.

É um **contrato de coluna completa**: as 5 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado.

| Coluna | Tipo | Rótulo da fonte | Observação |
|--------|------|-----------------|-----------|
| `TCKR_SYMB` | `str` | Código IF | Não é código de instrumento: em todas as linhas observadas vale `Termo de Taxa de Câmbio`; o _reader_ não impõe esse valor. |
| `DUE_DATE` | `date` | Vencimento | Vem como timestamp ISO à meia-noite; vira `datetime.date`. |
| `NMBR_BUSINESSES` | `Int64` | Número de negócios | Contagem de negócios do vencimento no pregão. |
| `NATIONAL_VOL` | `Decimal` | Volume (R$) | Volume financeiro em reais, exato. |
| `INTERNATIONAL_VOL` | `Decimal` | Volume (US$) | Volume financeiro em dólares, exato. |

### O que vale em todos os pregões lidos

- **Nenhuma coluna é inteiramente nula** nas 32 linhas lidas (13/11 a 09/12/2026).
- **Cada linha vem uma posição mais larga que o cabeçalho** (seis valores para cinco colunas), e a
  sexta é sempre `null`. Como a resposta é posicional, ela não tem nome; o _reader_ a descarta só
  quando está nula, e uma linha com valor nessa posição vira `ValueError`.
- Os volumes chegaram como inteiros JSON em todas as linhas lidas; ainda assim são `Decimal`, e um
  valor fracionário seria preservado sem passar por `float`.
- A tabela não traz a data do pregão: ela é a que você pediu, e a coluna `url` da proveniência
  guarda a data da requisição.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiEletronicTermReader

df = BdiEletronicTermReader(date(2026, 12, 9)).read()
print(df[["DUE_DATE", "NMBR_BUSINESSES", "NATIONAL_VOL", "INTERNATIONAL_VOL"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Só há dados dentro da janela do serviço (os últimos 21 pregões); para um feriado ou
fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiEletronicTermReader(date(2026, 12, 9), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
