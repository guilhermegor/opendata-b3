---
nav: TDA, valores nominais
nav_order: 21
readme_order: 17
readme: |
  [`BdiTdaReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/tda/) — os valores nominais dos TDA, publicados uma vez por mês (`TDA`).
---

# **TDA — valores nominais — BDI**

Leitura dos **valores nominais dos TDA** (tabela `TDA` da B3), publicada no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A tabela traz o valor nominal de cada tipo de TDA (`TDA1`, `TDA2`, `TDAM`, …). A B3 a publica
**uma vez por mês, no quinto dia útil**: em 07/12/2026 vieram 15 linhas, e em 03 e 04/12 nenhuma.
`BdiTdaReader` lê uma página e, num pregão sem publicação, devolve um `DataFrame` vazio com as
colunas do contrato.

É um **contrato de coluna completa**. O layout é o glossário oficial _TDA - Valores nominais
(Balcão)_ (15/12/2025), conferido contra respostas **ao vivo** de 07/12/2026: os mesmos três campos,
na mesma ordem. Dados anteriores a 11/12/2025 estão na página _Histórico de Renda Fixa_ da B3, não
neste endpoint.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Dia de publicação. |
| `TCKR_SYMB` | `string` | Tipo de TDA, no campo `TckrSymb` da fonte. |
| `NOMINAL_VALUE` | `Decimal` | Valor nominal, com duas casas (`106.45`). |

!!! warning "Divergências em relação ao glossário"
    O glossário chama o terceiro campo de _Volume nominal_ e o descreve como alfanumérico; a fonte
    o chama `NominalValue` e envia um número com duas casas, que parece valor unitário, não volume.
    O nome publicado é o da fonte. Além disso, `RPT_DT` traz o dia de publicação (`2026-12-07`), e o
    glossário declara o formato `MM/AAAA`.

`TckrSymb` guarda aqui o tipo de TDA, e não um _ticker_; o nome da fonte é mantido (`TCKR_SYMB`).

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiTdaReader

df = BdiTdaReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Fora do quinto dia útil do mês o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiTdaReader(date(2026, 12, 7), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
