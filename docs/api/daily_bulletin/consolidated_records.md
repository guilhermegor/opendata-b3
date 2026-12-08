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
| `ISIN` | `str` | Sempre o texto `-` na fonte. |
| `ISSUER` | `str` | Emissor. |
| `SETTLEMENT_DT` | `date` | Data de liquidação (à vista ou a termo). |
| `QUANTITY` | `Decimal` | Quantidade negociada. |
| `MINIMUM` | `Decimal` | Preço mínimo. |
| `AVERAGE` | `Decimal` | Preço médio ponderado. |
| `MAXIMUM` | `Decimal` | Preço máximo, **mas veja abaixo**. |
| `CLOSING` | `Decimal` | Último preço. |
| `REFERENCE_PRICE` | `Decimal` | Preço de referência. |
| `NUMBER_OF_TRADES` | `Int64` | Número de negócios: sempre nulo na fonte. |
| `VOLUME` | `Decimal` | Volume financeiro (R$). |
| `BUSINESS_CLASS` | `str` | `INTRAGRUPO`, `EXTRAGRUPO` ou `-`. |
| `OSC` | `str` | Oscilação: sempre o texto `-` na fonte. |

## Diferenças entre o glossário e a fonte

O _reader_ entrega o que a fonte envia, sem corrigir nada. Observado em 04/12/2026:

- **`MAXIMUM`** vale cerca de 10⁸ vezes `CLOSING` em quase todas as linhas (8 933 de 8 989 com
  quantidade positiva), embora o glossário o defina como o preço máximo do dia.
- **`NUMBER_OF_TRADES`** é nulo em todas as linhas; **`OSC`** e **`ISIN`** são `-` em todas. O
  glossário diz que um ISIN ausente aparece em branco e que a oscilação é um percentual.
- **`QUANTITY`** é `0` em 220 248 das 229 810 linhas, que mesmo assim trazem preços e volume.
- **`INSTRUMENT_CODE`** traz `CCCB` (52 linhas), que o glossário não lista.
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
