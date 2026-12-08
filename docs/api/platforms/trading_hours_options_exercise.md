# **Horários de negociação — Exercício de opções**

Leitura da segunda tabela da página _Mercado de ações (Bolsa)_ da B3 (_Exercício de Opções_).

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursOptionsExerciseReader` devolve **uma linha por mercado de opções** (opções sobre ações,
_units_, BDRs e ETFs; opções sobre índices) com as janelas de exercício antes e no vencimento.

| Coluna | Janela |
|--------|--------|
| `market` | Mercado |
| `before_expiry_manual_exercise_start` / `_end` | Exercício manual de posição titular, antes do vencimento |
| `at_expiry_manual_exercise_start` / `_end` | Exercício manual de posição titular, no vencimento |
| `at_expiry_positions_file_imbarq` | Arquivo de posições mais IMBARQ (uma hora; a página não divide em início e fim) |
| `at_expiry_contrary_exercise_start` / `_end` | _Contrary Exercise_ |
| `at_expiry_automatic_exercise_start` | Exercício automático de posição titular (só o início) |
| `notes` | Marcadores de rodapé por célula (o exercício automático traz `19:15(1)`) |

Os valores são texto; `–` vira `NA`.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursOptionsExerciseReader

df = TradingHoursOptionsExerciseReader().read()
print(df[["market", "at_expiry_automatic_exercise_start", "notes"]])
```
