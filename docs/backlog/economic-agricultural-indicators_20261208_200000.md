# #50 — Indicadores econômicos e agropecuários

Branch: `feat/50-economic-agricultural-indicators`.

## Checklist

- [x] Contrato `DERIVATIVES_MARKET_ECONOMIC_AGRICULTURAL_INDICATORS` e `DerivativesMarketEconomicAgriculturalIndicatorsReader`
- [x] Página `docs/api/search_trading_session/derivatives_market_economic_agricultural_indicators.md`
- [x] Testes unitários offline, conferidos contra o `ID261207` real
- [x] Registro nos arquivos compartilhados

## Decisões

- Fonte: `Indica.xls` (Layout Mercado de Derivativos - Indicadores Econômicos e Agropecuários, Parcial e Final idênticos).
- Nomes das colunas = rótulos do layout da B3, em português (regra do dono, 2026-12-08).
- O sinal está no primeiro caractere do campo de valor; a escala vem de `NUMERO_DECIMAIS_VALOR` por registro.
