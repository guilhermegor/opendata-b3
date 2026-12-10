# #82 — Outros limites diários de liquidez

Branch: `feat/82-other-daily-liquidity-limits`.

## Checklist

- [x] Contrato `OTHER_DAILY_LIQUIDITY_LIMITS` e `OtherDailyLiquidityLimitsReader`
- [x] Página `docs/api/search_trading_session/other_daily_liquidity_limits.md`
- [x] Testes unitários offline, conferidos contra cinco `LA` reais (2025-11-28 a 2026-12-07)
- [x] Registro nos arquivos compartilhados (seção, contratos, índice, `mkdocs.yml`, README)

## Decisões

- Colunas seguem os rótulos do layout da B3 (decisão do dono, 2026-12-08): `DATA`,
  `IDENTIFICACAO_CAMARA`, `ORIGEM_INSTRUMENTO`, `IDENTIFICACAO_INSTRUMENTO`,
  `SIMBOLO_INSTRUMENTO`; as duas últimas são `INFERIDO_`.
- O `LA` não tem layout próprio; usa a planilha do `LD`, que documenta cinco campos. O arquivo
  traz seis e nenhum `;` terminador. O quinto é sempre `0`: `INFERIDO_CAMPO_5`, texto. O sexto
  **não** é o limite do `LD` (em 2026-12-03 a 2026-12-09, `LA` tem `0` onde o `LD` traz limite
  em quase todos os ~8,5 mil instrumentos): `INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL`, `Decimal`.
- A base `_BasePregaoTerminatedTextReader` exige o `;`; o reader sobrescreve só `_to_csv`.

## Aberto

- Mover a checagem de terminador para um parâmetro da base `_BasePregaoTerminatedTextReader`
  removeria a duplicação do trecho de leitura em `_to_csv` (fora da superfície deste PR).
