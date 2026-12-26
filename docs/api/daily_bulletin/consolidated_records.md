---
nav: Negociação consolidada
nav_order: 3
readme_order: 5
readme: |
  [`BdiConsolidatedRecordsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_records/) — as negociações de renda fixa de balcão consolidadas por pregão (`ConsolidatedRecords`).
---

# **Negociação consolidada de renda fixa — BDI**

Leitura das negociações de **renda fixa de balcão** consolidadas no pregão (tabela
`ConsolidatedRecords` da B3), publicadas no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiConsolidatedRecordsReader` baixa a tabela do pregão, valida o **contrato** de colunas, aplica os
**tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com uma linha por
instrumento, data de liquidação e classificação do negócio (intragrupo ou extragrupo).

O endpoint é **paginado e grande**: 230 páginas de 1 000 linhas (229 810 linhas) em 04/12/2026. O
_reader_ lê até a primeira página vazia, o que baixa algumas centenas de megabytes por pregão.

A ordem padrão da B3 não é estável entre requisições. Sem ordenação, a mesma sessão devolveu
229 810 linhas das quais só 207 531 eram distintas: linhas se repetiam e outras se perdiam nas
fronteiras entre páginas. Por isso o _reader_ pede `?sort=TckrSymb,SettlementDt,BusinessClass`, o
agrupamento que o glossário descreve (_Código IF_, _Data Liquidação_ e _Classificação do Negócio_),
que identifica uma linha: as 229 810 linhas lidas ficaram todas distintas.

É um **contrato de coluna completa**: as 17 colunas da fonte são fixadas em ordem
(`bool_full_column=True`). Os nomes foram confirmados contra uma resposta **ao vivo** e o glossário
_Negociação consolidada (Balcão)_ (15/12/2025), que lista 16 termos; a 17ª coluna, `RPT_DT`, é a data
do relatório, oculta na UI da B3.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data do relatório (oculta na UI da B3, mas enviada no _payload_). |
| `TRADE_DATE` | `date` | Data do negócio. |
| `TCKR_SYMB` | `str` | Código IF. |
| `INSTRUMENT_CODE` | `str` | Tipo de instrumento (`CCB`, `CDB`, `LCA`, `LCI`, `CCI`…). |
| `ISIN` | `str` | Código ISIN; a fonte envia `-` quando o instrumento não tem (CCB, CDB, LCA, LCI). |
| `ISSUER` | `str` | Emissor. |
| `SETTLEMENT_DT` | `date` | Data de liquidação (à vista ou a termo). |
| `QUANTITY` | `Decimal` | Quantidade negociada. |
| `MINIMUM` | `Decimal` | Preço mínimo. |
| `AVERAGE` | `Decimal` | Preço médio ponderado. |
| `MAXIMUM_RAW` | `Decimal` | Preço máximo **como a B3 enviou**. Coluna acrescentada pelo _reader_. |
| `MAXIMUM` | `Decimal` | Preço máximo **corrigido** (veja abaixo); nulo se a linha não fecha. |
| `CLOSING` | `Decimal` | Último preço. |
| `REFERENCE_PRICE` | `Decimal` | Preço de referência. |
| `NUMBER_OF_TRADES` | `Int64` | Número de negócios; nulo nas linhas que a B3 envia sem ele. |
| `VOLUME` | `Decimal` | Volume financeiro (R$). |
| `BUSINESS_CLASS` | `str` | `INTRAGRUPO`, `EXTRAGRUPO` ou `-`. |
| `OSC` | `str` | Oscilação (percentual); a fonte envia `-` nas linhas sem ela. |

## Diferenças entre o glossário e a fonte

### Preço máximo com a vírgula perdida

Em parte das linhas a B3 envia o preço máximo multiplicado por 10⁸ (perde a vírgula decimal),
enquanto outras linhas da mesma sessão estão certas: 03/12/2026, 16/11/2026, 15/09/2026,
10/03/2026 e 16/12/2025 misturam os dois tipos (CDB, LCA, LCI e CCB erradas; CRI e CFF certas); em
04/12/2026 todas as linhas estavam erradas e na primeira página de 10/09/2025 todas estavam
certas. O glossário define a coluna como o preço máximo do dia.

O _reader_ corrige linha a linha, pela ordem de grandeza, e guarda o valor enviado:

- se `MAXIMUM_RAW / 10⁸ >= MINIMUM`, a linha está escalada e `MAXIMUM = MAXIMUM_RAW / 10⁸`
  (`Decimal` exato, sem arredondar); senão `MAXIMUM = MAXIMUM_RAW`;
- o resultado precisa fechar: `MINIMUM <= AVERAGE <= MAXIMUM`, com tolerância de 0,000001 porque
  `AVERAGE` vem com 6 casas nas linhas escaladas. Se não fechar, ou se `MINIMUM`, `AVERAGE` ou
  `MAXIMUM_RAW` faltar, for zero ou negativo, `MAXIMUM` é nulo;
- `CLOSING` não entra na conferência: fica legitimamente fora de `[MINIMUM, MAXIMUM]` em várias
  linhas. Nenhuma outra coluna de preço é escalada: `AVERAGE`, `CLOSING` e `REFERENCE_PRICE` ficaram
  entre 0,5 e 2 vezes o preço médio em todas as 229 810 linhas de 04/12/2026.

Se a B3 corrigir a fonte, os valores certos passam sem alteração. Conferência da regra (linhas
escaladas / mantidas / nulas): 04/12/2026 completo 229 810 / 0 / 0; amostras de 7 páginas em
03/12/2026 6 409 / 591 / 0, 16/11/2026 2 504 / 496 / 0, 15/09/2026 441 / 559 / 0, 10/03/2026
3 494 / 506 / 0, 16/12/2025 1 492 / 508 / 0; 10/09/2025 0 / 1 000 / 0.

### Outras diferenças

- **`INSTRUMENT_CODE`** traz `CCCB` (52 linhas em 04/12/2026), que o glossário não lista.
- A ordem da API põe `TCKR_SYMB` antes de `INSTRUMENT_CODE`; o glossário, o inverso. O acesso é por
  nome de coluna, então a ordem não altera nenhum valor.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiConsolidatedRecordsReader

df = BdiConsolidatedRecordsReader(date(2026, 12, 4)).read()
print(df[["TCKR_SYMB", "INSTRUMENT_CODE", "QUANTITY", "VOLUME"]].head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.

### Volume financeiro por tipo de instrumento

`VOLUME` é um `Decimal` exato, seguro para somar:

```python
print(df.groupby("INSTRUMENT_CODE")["VOLUME"].sum())
```

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiConsolidatedRecordsReader(
    date(2026, 12, 4), path_raw=Path("/data/bronze/b3")
).read()
```
