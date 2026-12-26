---
nav: "Horários — Exercício e bloqueio, antes do vencimento"
nav_order: 11
---

# **Horários de negociação — Exercício e bloqueio de opções, antes do vencimento**

Leitura da primeira tabela da página de exercício e bloqueio de opções dos derivativos da B3
(_Horário de negociação_ > _Derivativos_).

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader` devolve, por contrato de opção, a
janela de exercício e a janela de compra para bloqueio com risco de exercício. Colunas:
`CONTRATO`, `CODIGO` (`OPF BGI`), `EXERCICIO`, `COMPRA_PARA_BLOQUEIO_COM_RISCO_DE_EXERCICIO` e
`INFERIDO_NOTAS_DE_RODAPE`.

Cada janela é um intervalo numa só célula (`9:00 às 15:15`) e fica **como texto**, sem dividir em
início e fim.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader

df = TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader().read()
print(df[["CODIGO", "EXERCICIO", "COMPRA_PARA_BLOQUEIO_COM_RISCO_DE_EXERCICIO"]])
```
