# **Arquivos de mercado**

A seção `opendata_b3.market_files` lê calendários e _snapshots_ publicados nas páginas
institucionais da B3. Hoje ela traz o **calendário de vencimentos de opções**, a **série de atualização da Pesquisa por pregão**,
o **registro de debêntures** e o **sigma histórico**.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Calendário de vencimentos de opções](options_settlement_calendar.md)** —
  `OptionsSettlementCalendarReader`.
- **[Séries de atualização — Pesquisa por pregão](updates_search_by_trading_session_update_time_series.md)** —
  `UpdatesSearchByTradingSessionUpdateTimeSeriesReader`.
- **[Sigma histórico](historical_sigma.md)** — `HistoricalSigmaReader`.
- **[Características de Debêntures](debentures_characteristics.md)** —
  `DebenturesCharacteristicsReader`.
