---
nav: DI over
nav_order: 17
readme_order: 27
readme: |
  [`BdiDiOverReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/di_over/) — a taxa DI over (depósito interfinanceiro de um dia) de cada pregão (`DIover`).
---

# **Taxas DI over — BDI**

Leitura da taxa **DI over** de cada pregão (tabela `DIover` da B3), publicada no Boletim Diário do
Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A taxa DI over é a taxa média prefixada dos empréstimos interfinanceiros de um dia (operações
_overnight_), apurada de forma exponencial sobre um ano de 252 dias úteis.
`BdiDiOverReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os **tipos
declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com **uma linha por pregão**.

A tabela nunca passa de uma página: a data de referência (`RPT_DT`) identifica a linha, então o
_reader_ pede só a primeira página e não usa `?sort=`. Medido em 07/12/2026: uma linha para
03/12/2026 e para 04/12/2026, nenhuma para um feriado (20/11/2026) ou um fim de semana. Um pregão
sem dados devolve um `DataFrame` vazio, com as colunas do contrato.

É um **contrato de coluna completa**: as 6 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. O layout é o glossário oficial _Taxas DI Over_
(versão de 15/12/2025), conferido contra uma resposta **ao vivo**: os dois trazem as mesmas seis
colunas, na mesma ordem.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data de referência: o dia em que os negócios ocorreram. |
| `NMBR_OPS` | `Int64` | Número de operações realizadas na data (`TckrSymb` na fonte). |
| `FINANCIAL_VOLUME` | `Decimal` | Volume financeiro liquidado na data, exato. |
| `AVERAGE` | `Decimal` | Taxa média, exata. |
| `DAILY_FACTOR` | `Decimal` | Fator diário de capitalização, exato (até oito casas). |
| `SELIC_RATE` | `Decimal` | Taxa SELIC da data, exata. |

!!! warning "A API publica o número de operações como `TckrSymb`"
    O campo da API que traz o _Número de operações_ chama-se `TckrSymb` (o cabeçalho da própria
    tabela da B3 diz "Número de operações"). Publicá-lo assim criaria uma coluna `TCKR_SYMB` com
    uma contagem, e quem juntasse por essa coluna — um _ticker_ no resto da biblioteca — não
    casaria nada, sem erro algum. O _reader_ renomeia o campo para `NMBR_OPS`.

O glossário diz que um valor ausente aparece como "-", mas a fonte envia `null`: o volume
financeiro é `null` em quatro pregões (08/12/2025 a 11/12/2025), e o restante da linha vem
normal. O `null` vira valor ausente (`NA`), nunca `0`.

O glossário classifica todos os valores como "alfanumérico", mas a fonte envia números JSON; por
isso os valores são tipados como números. Todo valor com parte fracionária é `Decimal` exato, na
escala da fonte: o fator diário se compõe ao longo de 252 dias úteis, e o erro de um `float64`
cresceria junto com a série.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDiOverReader

df = BdiDiOverReader(date(2026, 12, 4)).read()
print(df[["RPT_DT", "NMBR_OPS", "AVERAGE", "DAILY_FACTOR", "SELIC_RATE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um feriado ou fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDiOverReader(date(2026, 12, 4), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
