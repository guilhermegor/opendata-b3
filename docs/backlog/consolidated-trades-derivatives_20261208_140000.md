# #194 e #195 — negócios consolidados de derivativos (`ConsolidatedTradesDerivatives[After]`)

Branch: `feat/194-bdi-derivatives-trades`.

## Checklist

- [x] `BdiConsolidatedTradesDerivativesReader` (22 colunas, paginado) e
  `BdiConsolidatedTradesDerivativesAfterReader` (19 colunas), sobre `_BaseBdiReader`
- [x] Contratos de coluna completa em `contracts/daily_bulletin/consolidated_trades_derivatives.py`
- [x] Conferido contra a resposta real de 07/12/2026
- [x] Testes com trechos reais; página de documentação; catálogo, README, mkdocs

## Decisões

- Dono aprovou implementar os dois (08/12/2026) apesar da sobreposição com #43/#44; todas as
  colunas do BDI mantidas, inclusive as que os arquivos não têm.
- Fonte separada: valores podem diferir levemente do arquivo (fotografia em outro horário);
  avisado nas docstrings e na página.
- `OSC` mantido como vem da API (glossário: `OscnPctg`).
