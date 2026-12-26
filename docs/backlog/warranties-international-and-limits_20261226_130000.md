# #107 e #108 — títulos internacionais e limites de aceitação (`warranties`)

Branch: `feat/107-warranties-international-and-limits`.

## Checklist

- [x] Base `_base_warranties_reader.py`: link pelo texto, download e limpeza da planilha
- [x] `WarrantiesInternationalSecuritiesReader` (#107)
- [x] `WarrantiesStocksUnitsEtfsReader` (#108), três abas e dois meses
- [x] Testes offline com linhas reais, páginas de documentação
- [x] Conferência contra a fonte real em 26/12/2026: 379 linhas e 2.664 linhas
- [ ] Docstring de `warranties/__init__.py` cita só os títulos públicos (fora da superfície)

## Decisões

- Layout inferido do conteúdo real, aprovado pelo dono em 26/12/2026.
- Aba desconhecida nos limites falha a leitura, para não omitir uma classe de ativo em silêncio.
