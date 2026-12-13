---
nav: "Horários — Ações"
nav_order: 1
---

# **Horários de negociação — Ações**

Leitura da primeira tabela da página _Horário de negociação_ > _Mercado de ações (Bolsa)_ da B3.

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursStocksReader` devolve **uma linha por mercado** (à vista e fracionário, a termo,
Grandes Lotes, opções, BDRs patrocinados e não patrocinados, ETFs de renda variável e fixa, opções
sobre índices) com o início e o fim de cada janela. O cabeçalho da página tem três níveis; o
_reader_ o achata e confere cada coluna contra o texto da própria página.

| Coluna | Janela |
|--------|--------|
| `MERCADO` | Mercado |
| `CANCELAMENTO_DE_OFERTAS_INICIO` / `_FIM` | Cancelamento de ofertas |
| `PRE_ABERTURA_INICIO` / `_FIM` | Pré-abertura |
| `NEGOCIACAO_INICIO` / `_FIM` | Negociação |
| `CALL_DE_FECHAMENTO_INICIO` / `_FIM` | Call de fechamento |
| `AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO` / `_FIM` | _After-Market_: cancelamento de ofertas |
| `AFTER_MARKET_NEGOCIACAO_INICIO` / `_FIM` | _After-Market_: negociação |
| `AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO_2` / `_FIM_2` | _After-Market_: segundo cancelamento de ofertas |
| `INFERIDO_NOTAS_DE_RODAPE` | Marcadores de rodapé por célula |

Os nomes são os rótulos da página em UPPER_SNAKE, sem acento, com os níveis do cabeçalho unidos por
`_`; a página imprime o cancelamento do _After-Market_ duas vezes, e a segunda ocorrência leva o
sufixo `_2`. `INFERIDO_NOTAS_DE_RODAPE` não existe na página (vem dos marcadores de rodapé), daí o
prefixo `INFERIDO_`.

Todas as colunas são texto. `-` e `–` viram `NA`. O marcador de rodapé do nome do mercado
(`Mercado de opções(2)`) sai do texto e entra em `INFERIDO_NOTAS_DE_RODAPE` como `MERCADO:2`.

!!! note "As três janelas do _After-Market_"
    A leitura anterior (stpstone) parava no _call_ de fechamento e perdia o _After-Market_. As
    três janelas fazem parte do contrato.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursStocksReader

df = TradingHoursStocksReader().read()
print(df[["MERCADO", "NEGOCIACAO_INICIO", "NEGOCIACAO_FIM", "AFTER_MARKET_NEGOCIACAO_INICIO"]])
```
