---
nav: Resumo das operações de derivativos
nav_order: 23
readme_order: 19
readme: |
  [`BdiDerivativesSummaryTradesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_summary_trades/) — o resumo das operações com derivativos no pregão, por linha de contrato (`DerivativesOperation2`).
---

# **Resumo das operações de derivativos — BDI**

Leitura do resumo do pregão de **derivativos** (tabela `DerivativesOperation2` da B3), publicado
no Boletim Diário do Pregão: uma linha por linha de contrato, mais os subtotais e totais gerais.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesSummaryTradesReader` baixa a tabela do pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com o
número de negócios, os contratos negociados e o volume total em R$ e em US$.

A tabela é curta (116 linhas em 10/12/2026) e cabe em **uma página**. Pedir a página 2 não
encerra a leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ lê só a primeira.

É um **contrato de coluna completa**: as 10 colunas da fonte são fixadas em ordem
(`bool_full_column=True`). A B3 não publica glossário para esta tabela: o **layout foi inferido do
_payload_ ao vivo** (10/12/2026). Cada linha traz ainda um 11º valor sem coluna, sempre nulo, que
o _reader_ descarta. Os nomes de campo são mantidos como a fonte envia, mesmo onde o rótulo
(`friendlyNamePt`) difere — `DERIVATIVES` é rotulado "Commodity".

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Linha de contrato; vazio nos subtotais e totais. |
| `CATEGORY` | `str` | Categoria ("Categoria"), por exemplo `PREGÃO ELETRÔNICO`, `BALCÃO`, `SUBTOTAL ...`. |
| `MARKET` | `str` | Mercado ("Mercado"), por exemplo `COMMODITIES`, `TAXAS DE JURO`. |
| `DERIVATIVES` | `str` | Ativo-objeto ("Commodity"); vazio nos subtotais. |
| `TIPO` | `str` | Tipo de contrato: `FUTURO`, `OPÇÃO DE COMPRA`, `OPÇÃO DE VENDA`...; vazio nos subtotais. |
| `NMBR_TRADES_DAY` | `Int64` | Número de negócios. |
| `NMBR_CNTRCTS_DAY` | `Int64` | Contratos negociados. |
| `TOTAL_VLM_RS` | `Decimal` | Volume total, em R$. |
| `TOTAL_VLM_US` | `Decimal` | Volume total, em US$. |
| `ORDER_COL` | `Int64` | Ordem da linha na tabela; **chave única** (1 a 116). |

Nenhuma coluna da fonte vem toda nula em 10/12/2026. O 11º valor, sem nome, é sempre nulo e é
descartado.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesSummaryTradesReader

df = BdiDerivativesSummaryTradesReader(date(2026, 12, 10)).read()
print(df[["TCKR_SYMB", "NMBR_TRADES_DAY", "TOTAL_VLM_RS"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesSummaryTradesReader(
    date(2026, 12, 10), path_raw=Path("/data/bronze/b3")
).read()
```
