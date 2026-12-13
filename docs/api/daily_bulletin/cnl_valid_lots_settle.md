---
nav: Lotes válidos para liquidação, café Conilon
nav_order: 16
readme_order: 25
readme: |
  [`BdiCnlValidLotsSettleReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/cnl_valid_lots_settle/) — os lotes de café Conilon aptos a liquidar um contrato futuro (`CNLValidLotsSettle`).
---

# **Lotes válidos para liquidação, café Conilon — BDI**

Leitura dos **lotes de café Conilon aptos a liquidar um contrato futuro** (tabela `CNLValidLotsSettle`
da B3), publicados no Boletim Diário do Mercado, na classificação _Indicadores e informativos_.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A B3 lista, por vencimento e faixa de deságio (o _vértice_), quantos lotes de café Conilon
certificados são válidos para a liquidação. `BdiCnlValidLotsSettleReader` baixa a tabela do pregão,
valida o **contrato** de colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e
devolve um `DataFrame` com **uma linha por vencimento e faixa de deságio**.

!!! warning "Não existe documento de layout da B3 para esta tabela"
    O glossário de Dados Públicos não lista PDF para ela (nem para a irmã de café Arábica,
    `ValidLotsSettle`, issue #19). O **layout foi inferido da resposta real**: a própria API declara
    o nome do campo, o rótulo em português e a dica de cada coluna. Quando a B3 publicar um
    glossário, ele deve ser conferido contra esta página.

O _reader_ é **paginado até a página vazia** e não usa `?sort=`. Medido em 20 pregões entre
11/11/2026 e 09/12/2026: **uma linha por pregão**, vencimento `X26` até 19/11 e `F27` a partir de
23/11; a página 2 vem vazia. O serviço só guarda uma **janela móvel de cerca de 20 pregões**
(`limitDate` `D-21`, que não são 21 dias corridos; em 11/12/2026 a data mais antiga com dados era 13/11/2026), e uma data fora
dela vem vazia, então não dá para recuperar histórico mais antigo por aqui. Um pregão sem dados (feriado 20/11/2026, fim de semana
05/12/2026) devolve um `DataFrame` vazio, com as colunas do contrato.

É um **contrato de coluna completa**: as 8 colunas da fonte são fixadas em ordem
(`bool_full_column=True`). Uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 passa adiante na leitura (com o nome em `UPPER_SNAKE_CASE` e o valor como a fonte enviou, sem tipo declarado)
e é apontada como _drift_ pela verificação de contratos.

| Coluna | Tipo | Rótulo da fonte | Observação |
|--------|------|-----------------|-----------|
| `TCKR` | `str` | Vencimento | Código do vencimento (`F27`: janeiro de 2027). |
| `TCKR_SYMB` | `str` | Vencimento | Rótulo da faixa (`F27  - Vértice 0.0`, com dois espaços). Oculta na tela da B3. |
| `AGIO` | `Int64` | Ágio++ | Só o rótulo da fonte (_Ágio++_); o significado não é verificável nos dados. |
| `BASE` | `Int64` | Ágio+ | Só o rótulo da fonte (_Ágio+_); o significado não é verificável nos dados. |
| `DES_AGIO` | `Int64` | Base | Só o rótulo da fonte (_Base_); o significado não é verificável nos dados. |
| `TOTAL` | `Int64` | Total | Total de lotes da linha. |
| `PERCE` | `Decimal` | Total (%) | Rótulo _Total (%)_; compatível com a participação da linha no total do dia, de 0 a 100. |
| `PERCE_DESAGIO` | `Decimal` | Deságio (%) | Percentual de deságio da faixa (`Vértice 0.0` é 0). |

### Nomes de campo que não batem com o rótulo

Os nomes seguem os identificadores da fonte e **não foram renomeados**, mas três discordam do
próprio rótulo: o campo `Base` tem o rótulo _Ágio+_, o campo `DesAgio` tem o rótulo _Base_, e o
campo `Perce` tem o rótulo _Total (%)_. Para o significado, vale o rótulo, que é a palavra da
própria fonte. Os dados ainda não permitem conferir _Ágio+_ contra _Base_, porque `AGIO` e `BASE`
valeram `0` em todos os pregões lidos; o que eles mostram é `TOTAL = DES_AGIO` (com `AGIO = BASE = 0`, a soma
`AGIO + BASE + DES_AGIO` é compatível, sem ser provada) e `PERCE = 100` na única linha de cada pregão, compatível com
a fatia da linha no total do dia. A tabela irmã de café Arábica (`ValidLotsSettle`)
tem **outro desenho** (nove colunas, com `NonStandard`, e rótulos iguais aos nomes de campo), então
não serve de prova para esta. A tabela não traz data: o pregão é o
que você pediu, e a coluna `url` da proveniência guarda a data da requisição.

### O que vale em todos os pregões lidos

- **Nenhuma coluna é inteiramente nula.** `AGIO` e `BASE` valem `0` em todos os pregões lidos
  (zero, não nulo).
- Todo pregão lido tem `DES_AGIO = TOTAL = 20` e `PERCE = 100`, na faixa `Vértice 0.0`.
- **Cada linha vem uma posição mais larga que o cabeçalho** (nove valores para oito colunas), e a
  nona é sempre `null`. Como a resposta é posicional, ela não tem nome; o _reader_ a descarta
  só quando está nula, e uma linha com valor nessa posição vira `ValueError`.
- A fonte envia os números inteiros como inteiros JSON, e os percentuais viram `Decimal` exato
  (um percentual como `0.56` é `Decimal("0.56")`, nunca `float`; o Conilon ainda não
  serviu percentual fracionário, o exemplo vem da tabela Arábica).

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiCnlValidLotsSettleReader

df = BdiCnlValidLotsSettleReader(date(2026, 12, 9)).read()
print(df[["TCKR", "TCKR_SYMB", "DES_AGIO", "TOTAL", "PERCE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Só há dados dentro da janela do serviço (cerca de 20 pregões); para um feriado ou
fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiCnlValidLotsSettleReader(date(2026, 12, 9), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
