---
nav: "Horários — Exercício de opções"
nav_order: 2
---

# **Horários de negociação — Exercício de opções**

Leitura da segunda tabela da página _Mercado de ações (Bolsa)_ da B3 (_Exercício de Opções_).

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursOptionsExerciseReader` devolve **uma linha por mercado de opções** (opções sobre ações,
_units_, BDRs e ETFs; opções sobre índices) com as janelas de exercício antes e no vencimento.

| Coluna | Janela |
|--------|--------|
| `MERCADO` | Mercado |
| `EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_INICIO` / `_FIM` | Exercício manual de posição titular, antes do vencimento |
| `EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_MANUAL_DE_POSICAO_TITULAR_INICIO` / `_FIM` | Exercício manual de posição titular, no vencimento |
| `EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ARQUIVO_DE_POSICOES_MAIS_IMBARQ` | Arquivo de posições mais IMBARQ (uma hora; a página não divide em início e fim) |
| `EXERCICIO_DE_OPCOES_NO_VENCIMENTO_CONTRARY_EXERCISE_INICIO` / `_FIM` | _Contrary Exercise_ |
| `EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_AUTOMATICO_DE_POSICAO_TITULAR_INICIO` | Exercício automático de posição titular (só o início) |
| `INFERIDO_NOTAS_DE_RODAPE` | Marcadores de rodapé por célula (o exercício automático traz `19:15(1)`); não existe na página |

Os nomes são os rótulos da página em UPPER_SNAKE, sem acento, nunca traduzidos nem abreviados.

Os valores são texto; `–` vira `NA`.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursOptionsExerciseReader

df = TradingHoursOptionsExerciseReader().read()
print(df[["MERCADO", "INFERIDO_NOTAS_DE_RODAPE"]])
```
