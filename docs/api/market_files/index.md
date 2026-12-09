# **Arquivos de mercado**

A seção `opendata_b3.market_files` lê conjuntos de dados servidos pelo _proxy_ de volatilidade do
sistema de listados da B3 (`sistemaswebb3-listados.b3.com.br/securitiesVolatilityProxy`). Hoje ela
traz o **sigma histórico**.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Sigma histórico](historical_sigma.md)** — `HistoricalSigmaReader`.
