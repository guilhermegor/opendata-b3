---
nav: Sigma histórico
nav_order: 3
---

# **Sigma histórico**

Leitura da volatilidade histórica do Ibovespa e dos ativos listados, do endpoint
`securitiesVolatilityProxy/SecuritiesVolatilityCall/GetListVolatilities` da B3 (página
"Volatilidades dos ativos > Desvio-Padrão").

> **Veja também:** [Visão geral da seção](index.md)

---

## Descrição

`HistoricalSigmaReader` devolve **uma linha por ativo** (447 em 08/12/2026: o Ibovespa, com `CODE`
e `SERIE` vazios, mais 446 ativos), em quatro páginas de até 120. O _reader_ pagina até
`totalPages` e falha se o número de linhas diferir de `totalRecords`. O endpoint serve apenas o
_snapshot_ corrente e não tem parâmetro de data.

`CODE` não é chave única: a B3 pode listar o mesmo código com dois nomes (em 26/12/2026, `PRIO3`
aparece como `PETRORIO` e como `PRIO`). As linhas são devolvidas como vieram.

A B3 não publica documento de layout. A definição vem do arquivo de rótulos da própria página:
"volatilidade calculada através do desvio-padrão histórico dos retornos logarítmicos do ativo no
período considerado". O número final de cada coluna é a janela em **meses**. A B3 não declara a
convenção de anualização.

## Colunas

Os nomes são as chaves do JSON da B3, em `UPPER_SNAKE`.

| Coluna | Tipo | Significado (rótulo da B3) |
|--------|------|----------------------------|
| `CODE` | `str` | Código de Negociação |
| `TRADING_NAME` | `str` | Nome |
| `SERIE` | `str` | Especificação (espécie e nível de governança, ex.: `ON NM`) |
| `STANDARD_DEVIATION1`, `3`, `6`, `12` | `Decimal` | Desvio Padrão na janela de 1, 3, 6 e 12 meses |
| `ANNUALIZED_VOLATILITY1`, `3`, `6`, `12` | `Decimal` | Volatilidade Anualizada (%), em pontos percentuais |

Os números chegam como texto pt-BR e viram `Decimal` exato, nunca _float_.

Se a B3 remover uma dessas chaves, a leitura falha com `ContractError`. Uma chave nova não quebra a
leitura: vira uma coluna `str` a mais, com o nome em `UPPER_SNAKE`.

## Exemplo

```python
from opendata_b3.market_files import HistoricalSigmaReader

df = HistoricalSigmaReader().read()
print(df[["CODE", "STANDARD_DEVIATION12"]].head())
```
