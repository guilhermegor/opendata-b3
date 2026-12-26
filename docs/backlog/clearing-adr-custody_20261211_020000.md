# #8 — leitor de ações custodiadas do programa de ADR (`Custody`)

Branch: `feat/8-clearing-adr-custody`.

## Checklist

- [x] `BdiClearingAdrCustodyReader` em `daily_bulletin/clearing_adr_custody.py`, sobre `_BaseBdiReader`
- [x] Contrato `BDI_CLEARING_ADR_CUSTODY` de coluna completa (3 colunas, em ordem da fonte)
- [x] Layout inferido do _payload_ ao vivo (a B3 não publica glossário; decisão de 10/12/2026)
- [x] Conferido contra a resposta real: 64 linhas (09/12/2026) e 65 (04/12/2026), uma página
- [x] Testes com trechos reais; página de documentação; estado da tabela em `bin/bdi_catalog.py`

## Decisões

- A quarta posição de cada linha não tem nome e é nula em todas as linhas; a base já a descarta e
  falha se vier um valor (`_trim_unnamed_tail`). Nada se perde.
- `TCKR_SYMB` guarda o nome da empresa; o nome do campo na fonte é mantido.
- Chave de unicidade: `(TCKR_SYMB, TYPE)` — única nas duas sessões lidas.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
