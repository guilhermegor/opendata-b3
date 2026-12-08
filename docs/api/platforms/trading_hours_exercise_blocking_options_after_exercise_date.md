# **Horários de negociação — Exercício e bloqueio de opções, no vencimento e depois**

Leitura da segunda tabela da página de exercício e bloqueio de opções dos derivativos da B3
(_Trading hours_ > _Derivatives_).

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursExerciseBlockingOptionsAfterExerciseDateReader` devolve, por contrato de opção, a
janela de exercício (`Automatic` ou um intervalo como `9:00 - 16:00`) e as de bloqueio sem risco de
exercício e do titular. Colunas: `contract`, `ticker`, `exercise`,
`blocking_without_exercise_risk`, `blocking_holder` e `notes`.

Os valores ficam como texto, porque a coluna mistura `Automatic`, intervalos e `-` (`NA`). Na
coleta de 08/12/2026 as duas colunas de bloqueio estavam vazias em todas as linhas.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursExerciseBlockingOptionsAfterExerciseDateReader

df = TradingHoursExerciseBlockingOptionsAfterExerciseDateReader().read()
print(df[["ticker", "exercise"]])
```
