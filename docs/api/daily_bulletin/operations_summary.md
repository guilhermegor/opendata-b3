---
nav: Resumo das operações de ações
nav_order: 23
readme_order: 19
readme: |
  [`BdiOperationsSummaryReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/operations_summary/) — o resumo das operações do mercado de ações, por tipo de negociação e por índice (`StocksOperationSummary`).
---

# **Resumo das operações de ações — BDI**

Leitura da tabela `StocksOperationSummary` da B3, publicada no Boletim Diário do Pregão: o resumo das operações do mercado de ações, por tipo de negociação e por índice.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiOperationsSummaryReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. A B3 não publica documento de layout para esta tabela: o
**layout foi inferido do _payload_ ao vivo**.

> **Atenção: não some as linhas.** A tabela mistura parcelas, subtotais, o total geral e recortes
> por segmento e índice (`PARTIC. ...`) que se sobrepõem. O _reader_ publica as linhas **como a B3
> as envia**, sem conferir totais.

De 53 a 58 linhas por pregão, medidas em 19 pregões (27/11/2026 a 23/12/2026):

- `TOTAL A VISTA`, em número de negócios, é `LOTE PADRAO` + `FRACIONARIO` + `DEMAIS ATIVOS` menos
  `PARTIC BALCÃO ORGANIZADO` em 18 dos 19 pregões; em 16/12/2026 difere (em 3 negócios).
- `TOTAL GERAL` é maior que a soma dos subtotais e linhas listados (à vista, exercício, termo, opções,
  BovespaFix e leilão) em **todos** os pregões, de 167.370 a 453.319 negócios. **Causa
  desconhecida.**
- Muitos nomes têm **espaço no final** (`"LOTE PADRAO "`); use `.str.strip()` para filtrar.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | "Discriminação": descrição da linha, **não** um ticker. Única por pregão. |
| `NMBR_TRADES_DAY` | `Int64` | "Número de negócios". |
| `THOUSAND_TITLES` | `Int64` | "Títulos mil". Nulo em 20 das 1.062 linhas. |
| `PART1` | `Decimal` | "Participação (%)" que acompanha os títulos. |
| `VALUE_IN_THOUSAND` | `Decimal` | "Valor (R$) mil". |
| `PART2` | `Decimal` | "Participação (%)" que acompanha o valor. |
| `ORDER_COL` | `Int64` | Posição da linha (coluna oculta na tela); única por pregão. |

A associação de `PART1` e `PART2` às colunas vizinhas segue a ordem da tabela: a B3 usa o mesmo
rótulo nas duas.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiOperationsSummaryReader

df = BdiOperationsSummaryReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "NMBR_TRADES_DAY", "VALUE_IN_THOUSAND"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiOperationsSummaryReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
