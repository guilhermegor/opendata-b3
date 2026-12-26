---
nav: Evolução dos índices
nav_order: 19
readme_order: 15
readme: |
  [`BdiIndexesDayBehaviorReader`, `BdiIndexesSharesBehaviorReader` e `BdiIndexesClosingEvolutionReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_closing_evolution/) — os preços do pregão, o comportamento das ações e a variação dos índices da B3 (`INDEXES`).
---

# **Evolução dos índices — BDI**

Leitura da tabela `INDEXES` do Boletim Diário do Mercado (_Evolução dos índices_).

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md)

---

## Descrição

A resposta é uma árvore: 34 índices e, em cada um, **três tabelas de _layouts_ diferentes**. Há um
_reader_ por tabela, e cada um devolve **uma linha por índice**. A coluna `INDEX_CODE` é o nome do
índice na B3. A tabela é escolhida pelo rótulo da B3; se um índice não trouxer exatamente as três
tabelas conhecidas, a leitura falha.

| _Reader_ | Tabela da B3 |
|----------|--------------|
| `BdiIndexesDayBehaviorReader` | Comportamento no Dia |
| `BdiIndexesSharesBehaviorReader` | Comportamento das Ações |
| `BdiIndexesClosingEvolutionReader` | Evolução dos Fechamentos |

Medido nos 19 pregões de 27/11/2026 a 23/12/2026:

- 33 linhas em cada tabela: o índice `IBOVESPA BR+` veio vazio em todos;
- `TCKR_SYMB` difere de `INDEX_CODE` em três índices (`IBRX100` envia `IBrX100`, `IMATBASICOS`
  envia `IMAT BASICOS` e `AGFS` envia `IAGRO FFS B3`);
- os valores mudam a cada pregão, mas a tabela **não tem coluna de data**: `date_ref` é o pregão
  cuja resposta você leu.

A B3 não publica documento de colunas para esta tabela: o _layout_ é o da resposta real, aprovado
pelo dono do repositório em 26/12/2026.

### Comportamento no Dia

Em pontos, todas `Decimal`: `OPEN_PRIC` (Abertura), `MIN_PRIC` (Mínimo), `MAX_PRIC` (Máximo),
`LAST_PRIC` (Fechamento), `TRAD_AVRG_PRIC` (Média aritimética, grafia da B3) e
`TRAD_AVRG_PRIC_POND` (Média ponderada). A média ponderada do `BDRX` veio nula em todos os pregões.

### Comportamento das Ações

`ACT_NMBR_HIGH` (Altas), `ACT_NMBR_LOW` (Baixas), `ACT_NMBR_STBL` (Estáveis), `NO_NGTTNS` (Sem
negociações) e `TOTAL` são `Int64`; a B3 envia o total como texto.

- Uma contagem pode ser nula. Somando o nulo como zero, as quatro contagens fecham com `TOTAL`,
  **exceto no `BDRX` de 17/12 a 23/12**, em que as quatro vieram nulas.
- `MNM_VALUE_YEAR` (Mínimo no ano) e `MXM_VALUE_YEAR` (Máximo no ano) são texto com valor e dia
  (`160538 - 02 JAN`), sem o ano; o _reader_ não os separa.

### Evolução dos Fechamentos

`IN_DAY` (Do dia), `YESTERDAY` (Ontem), `IN_THE_WEEK` (Na semana), `IN_WEEK` (Em uma semana),
`IN_THE_MONTH` (No mês), `IN_MONTH` (Em um mês), `IN_THE_YEAR` (No ano) e `IN_YEAR` (Em um ano),
todas `Decimal`.

!!! warning "São frações, não percentuais"
    O título da tabela na B3 é "(%)", mas `-0.0086` significa -0,86%: o valor de `IN_DAY` confere
    com a razão entre os fechamentos de dois pregões. A fonte envia resíduos de ponto flutuante
    (`0.021400000000000002`), mantidos como vêm.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiIndexesClosingEvolutionReader

df = BdiIndexesClosingEvolutionReader(date(2026, 12, 22)).read()
print(df[["INDEX_CODE", "IN_DAY", "IN_THE_YEAR"]])
```

`date_ref` é **obrigatório**. Um pregão sem dados devolve um `DataFrame` vazio, com as colunas do
contrato.
