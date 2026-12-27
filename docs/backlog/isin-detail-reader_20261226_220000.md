# #417 — leitor do detalhe de ISIN

Branch: `feat/417-isin-detail-reader`.

## Checklist

- [x] Chaves medidas ao vivo (815 ISINs respondidos): 61 chaves
- [x] `B3IsinDetailReader`, contrato e testes offline com respostas reais
- [x] ISINs conferidos (formato e dígito verificador) antes de qualquer requisição
- [x] Corpo vazio, ISIN diferente ou campo obrigatório ausente levantam `ValueError`
- [x] Página em `docs/api/market_data/` e índice da seção
