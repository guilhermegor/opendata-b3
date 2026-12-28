---
nav: Negócios consolidados do pregão
nav_order: 26
readme_order: 31
readme: |
  [`BdiConsolidatedTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_trades/) — os negócios consolidados do pregão por instrumento (`TradeInformationConsolidatedFile`), via `arquivos.b3.com.br/api/download`: preços, quantidade de negócios e volume financeiro.
---

# **Negócios consolidados do pregão — `TradeInformationConsolidatedFile`**

Leitura do arquivo de negócios consolidados do pregão regular, publicado em
`arquivos.b3.com.br`. Traz, por instrumento, as estatísticas de preço, a quantidade de negócios e o
volume financeiro do dia.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`BdiConsolidatedTradesReader` pede o arquivo da data `date_ref`, baixa o CSV e devolve **uma linha por
instrumento**. O layout vem do **Glossário — Dados Públicos**, _Negócios Consolidados do Pregão (Listados)_,
versão 3 (15/05/2023) —
[`TradeInformationConsolidatedFileV3_PT.pdf`](https://www.b3.com.br/data/files/F8/42/7A/61/FEC4A8103234E0A8AC094EA8/TradeInformationConsolidatedFileV3_PT.pdf)
— e tem 15
colunas; o contrato é de **coluna completa**, ou seja, exige todas elas.

O download tem dois passos: `api/download/requestname?fileName=…&date=AAAA-MM-DD&recaptchaToken=`
devolve um JSON com um _token_, e `api/download/?token=…` serve o arquivo. O CSV **não** vem
zipado: separador `;`, vírgula decimal e datas ISO.

A **primeira linha não é o cabeçalho**: é uma linha de status, `Status do Arquivo: Final`. O
_reader_ exige essa linha, a descarta e guarda o valor em `str_file_status`; qualquer status
diferente de `Final` gera um aviso no log, porque um arquivo preliminar lido como definitivo é um
pregão errado sem erro nenhum.

| Coluna | Termo (PT) | Descrição |
|--------|------------|-----------|
| `RPT_DT` | DataDoRelatório | Data de referência da informação. |
| `TCKR_SYMB` | TickerSymbol | Código que identifica o instrumento negociado em bolsa. |
| `ISIN` | ISIN | _International Securities Identification Number_, código único do ativo. |
| `SGMT_NM` | SegmentName | Nome do segmento. |
| `MIN_PRIC` | MinimumPrice | Preço mínimo do dia. |
| `MAX_PRIC` | MaximumPrice | Preço máximo do dia. |
| `TRAD_AVRG_PRIC` | TradeAveragePrice | Preço médio dos negócios do dia. |
| `LAST_PRIC` | LastPrice | Preço de fechamento do dia. |
| `OSCN_PCTG` | OscillationPercentage | Percentual de oscilação. |
| `ADJSTD_QT` | AdjustedQuote | Cotação de ajuste (futuro) e opções com ajustes. |
| `ADJSTD_QT_TAX` | AdjustedQuoteTax | Cotação de ajuste (futuro) e opções com ajustes, em taxa. |
| `REF_PRIC` | ReferencePrice | Preço de referência. |
| `TRAD_QTY` | TradeQuantity | Quantidade de negócios no dia. |
| `FIN_INSTRM_QTY` | FinancialInstrumentQuantity | Quantidade de contratos/títulos negociados no dia. |
| `NTL_FIN_VOL` | NationalFinancialVolume | Volume financeiro negociado no dia, em R$. |

Os nomes das colunas são os do arquivo em `UPPER_SNAKE_CASE` (`TckrSymb` vira `TCKR_SYMB`).

| Tipagem | Colunas |
|---------|---------|
| `datetime.date` | `RPT_DT` |
| `decimal.Decimal` exato | `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`, `LAST_PRIC`, `OSCN_PCTG`, `ADJSTD_QT`, `ADJSTD_QT_TAX`, `REF_PRIC`, `NTL_FIN_VOL` |
| `Int64` | `TRAD_QTY`, `FIN_INSTRM_QTY` |

As demais colunas preservam o texto exato da fonte. A vírgula decimal vira ponto **como texto**,
antes da leitura, então nenhum valor passa por `float`.

### Colunas não documentadas

Nenhuma. Os arquivos reais de 01/09/2025, 04/12/2026 e 07/12/2026 trazem exatamente as 15 colunas
do glossário. Uma coluna nova que a B3 passe a enviar fluiria como texto, sem derrubar a leitura.

### O que o arquivo real traz de irregular

- Instrumentos sem negócio no dia (por exemplo, séries de futuros só com ajuste) chegam com preços,
  quantidades e volume **vazios**: ficam nulos, e `ADJSTD_QT` ou `REF_PRIC` podem ser a única
  informação da linha.
- O glossário descreve `RptDt` como `DD/MM/AAAA`, mas o arquivo real traz data ISO (`AAAA-MM-DD`).
- O arquivo não traz o **exercício de opções** (mercado `012` do layout das séries históricas da B3),
  que a tabela `ConsolidatedTradesEquities` do BDI mostra com mercado `12`: faltavam 1.789 linhas em
  18/12/2026 (de 5.871) e 200 em 23/12/2026 (de 2.231).

---

## Exemplos

### Ler os negócios de um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiConsolidatedTradesReader

reader = BdiConsolidatedTradesReader(date(2026, 12, 7))
df = reader.read()
print(reader.str_file_status)  # "Final"
print(df[["TCKR_SYMB", "SGMT_NM", "LAST_PRIC", "NTL_FIN_VOL"]].head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiConsolidatedTradesReader(
    date(2026, 12, 7), path_raw=Path("/data/bronze/b3")
).read()

print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```

Com `path_raw`, ficam no disco a resposta JSON do pedido e o CSV exatamente como a B3 o serviu.
