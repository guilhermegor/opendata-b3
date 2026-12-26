---
nav: "Horários — Exercício e bloqueio, no vencimento"
nav_order: 12
---

# **Horários de negociação — Exercício e bloqueio de opções, no vencimento e depois**

Leitura da segunda tabela da página de exercício e bloqueio de opções dos derivativos da B3
(_Horário de negociação_ > _Derivativos_).

> **Veja também:** [Visão geral da seção Plataformas](index.md) · [Uso](../../usage.md)

---

## Descrição

`TradingHoursExerciseBlockingOptionsAfterExerciseDateReader` devolve, por contrato de opção, a
janela de exercício (`Automático` ou um intervalo como `9:00 às 16:00`) e as de bloqueio sem risco de
exercício e do titular. Colunas: `CONTRATO`, `CODIGO`, `EXERCICIO`,
`COMPRA_PARA_BLOQUEIO_COM_RISCO_DE_EXERCICIO`, `COMPRA_PARA_BLOQUEIO_TITULARIDADE` e
`INFERIDO_NOTAS_DE_RODAPE`.

Os valores ficam como texto, porque a coluna mistura `Automático`, intervalos e `-` (`NA`). Na
coleta de 08/12/2026 as duas colunas de bloqueio estavam vazias em todas as linhas.

---

## Exemplos

```python
from opendata_b3.platforms import TradingHoursExerciseBlockingOptionsAfterExerciseDateReader

df = TradingHoursExerciseBlockingOptionsAfterExerciseDateReader().read()
print(df[["CODIGO", "EXERCICIO"]])
```
