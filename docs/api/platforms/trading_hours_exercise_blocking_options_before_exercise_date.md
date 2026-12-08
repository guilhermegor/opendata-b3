# **Horários de negociação — Exercício e bloqueio de opções, antes do vencimento**

Leitura da primeira tabela da página de exercício e bloqueio de opções dos derivativos da B3
(_Trading hours_ > _Derivatives_).

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader` devolve, por contrato de opção, a
janela de exercício e a janela de compra para bloqueio com risco de exercício. Colunas:
`contract`, `ticker` (`OPF BGI`), `exercise`, `blocking_purchase_with_exercise_risk` e `notes`.

Cada janela é um intervalo numa só célula (`9:00 - 15:15`) e fica **como texto**, sem dividir em
início e fim.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader

df = TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader().read()
print(df[["ticker", "exercise", "blocking_purchase_with_exercise_risk"]])
```
