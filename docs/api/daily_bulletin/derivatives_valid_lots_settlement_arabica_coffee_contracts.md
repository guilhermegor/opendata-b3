---
nav: Lotes válidos para liquidação, café Arábica
nav_order: 16
readme_order: 25
readme: |
  [`BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_valid_lots_settlement_arabica_coffee_contracts/) — os lotes de café Arábica aptos a liquidar um contrato futuro (`ValidLotsSettle`).
---

# **Lotes válidos para liquidação, café Arábica — BDI**

Leitura dos **lotes de café Arábica aptos a liquidar um contrato futuro** (tabela
`ValidLotsSettle` da B3), publicados no Boletim Diário do Mercado, na classificação _Indicadores e
informativos_.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A B3 lista, por vencimento e faixa de deságio (o _vértice_), quantos lotes de café Arábica
certificados são válidos para a liquidação, separados em ágio, base, deságio e fora do padrão.
`BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader` baixa a tabela do pregão, valida
o **contrato** de colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e
devolve um `DataFrame` com **uma linha por vencimento e faixa de deságio**.

!!! warning "Layout inferido do payload ao vivo"
    O glossário de Dados Públicos não lista documento para esta tabela. O **layout foi inferido
    do payload ao vivo** (pregões de 13/11/2026 a 10/12/2026): a própria API declara o nome do
    campo, o rótulo em português e a dica de cada coluna. Quando a B3 publicar um glossário, ele
    deve ser conferido contra esta página.

O _reader_ é **paginado até a página vazia** e não usa `?sort=`. Medido em 19 pregões entre
13/11/2026 e 10/12/2026: **de seis a oito linhas por pregão**, todas do vencimento `Z26`; a página
2 vem vazia (não repete a página 1), e `?sort=TckrSymb` devolve as mesmas linhas na mesma ordem. O
serviço só guarda os últimos 21 dias úteis (`limitDate` `D-21`). Um pregão sem dados (feriado
20/11/2026, fim de semana 06/12/2026) devolve um `DataFrame` vazio, com as colunas do contrato.

É um **contrato de coluna completa**: as 9 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado.

| Coluna | Tipo | Rótulo da fonte | Observação |
|--------|------|-----------------|-----------|
| `TCKR` | `str` | Vencimento | Código do vencimento (`Z26`: dezembro de 2026). |
| `TCKR_SYMB` | `str` | Vencimento | Rótulo da faixa (`Z26  - Vértice 0.5`, com dois espaços); **chave única** do pregão. Oculta na tela da B3. |
| `AGIO` | `Int64` | Ágio | Lotes negociados a preço acima do nominal. |
| `BASE` | `Int64` | Base | Lotes de preço nominal (a quantidade que compõe um lote padrão). |
| `DES_AGIO` | `Int64` | Deságio | Lotes negociados a preço abaixo do nominal. |
| `NON_STANDARD` | `Int64` | Fora do padrão | Lotes fora do padrão. Oculta na tela da B3, mas servida. |
| `TOTAL` | `Int64` | Total | Total de lotes da linha. |
| `PERCE` | `Decimal` | Total (%) | Participação da linha no total do dia, de 0 a 100. |
| `PERCE_DESAGIO` | `Decimal` | Deságio (%) | Percentual de deságio da faixa (`Vértice 0.5` é 0,5). |

Os nomes seguem os identificadores da fonte e **não foram renomeados**; nenhuma coluna leva o
prefixo `INFERIDO_`, porque a fonte nomeia todas. Ao contrário da irmã de café Conilon
(`CNLValidLotsSettle`), aqui os rótulos batem com os nomes dos campos, e há uma coluna
a mais, `NonStandard`. A tabela não traz data: o pregão é o que você pediu, e a coluna `url` da
proveniência guarda a data da requisição.

### O que vale em todos os pregões lidos

- **Nenhuma coluna é inteiramente nula.** `AGIO` e `NON_STANDARD` valem `0` em todos os pregões
  lidos (zero, não nulo).
- `TOTAL` é exatamente `AGIO + BASE + DES_AGIO + NON_STANDARD` em toda linha.
- A soma de `PERCE` no dia fica entre 99,98 e 100,02: a fonte arredonda cada linha a duas casas.
- **Cada linha vem uma posição mais larga que o cabeçalho** (dez valores para nove colunas), e a
  décima é sempre `null`. Como a resposta é posicional, ela não tem nome; o _reader_ a descarta
  só quando está nula, e uma linha com valor nessa posição vira `ValueError`.
- Os percentuais viram `Decimal` exato a partir do texto da fonte (`0.56` é `Decimal("0.56")`,
  nunca `float`; um `96.10` manteria o zero final).

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import (
    BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader,
)

df = BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader(date(2026, 12, 10)).read()
print(df[["TCKR_SYMB", "BASE", "DES_AGIO", "TOTAL", "PERCE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Só há dados dentro da janela do serviço (os últimos 21 dias úteis; antes dela a leitura também vem vazia); para um feriado ou
fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader(
    date(2026, 12, 10), path_raw=Path("/data/bronze/b3")
).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
