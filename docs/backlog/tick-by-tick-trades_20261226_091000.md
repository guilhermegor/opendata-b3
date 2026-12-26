# #218 e #219 — negócio a negócio (derivativos e renda variável)

Branch: `feat/218-tick-by-tick-trades`. Closes #218 and #219.

Leiaute aprovado pelo dono em 26/12/2026: os CSVs do `drp.b3.com.br`, com o glossário Listados
(15/05/2023) mais a 12ª coluna `TipoDoCanal`.

## Checklist

- [x] Nenhum reader existente lê esses arquivos (`BdiTradeReader` é o balcão de renda fixa)
- [x] Leitura em blocos, sem lista Python de linhas; estrutura conferida antes do primeiro bloco
- [x] Contratos de 12 colunas, readers, testes com linhas inteiras dos arquivos reais
- [x] Páginas, índice da seção, README, `mkdocs.yml` e `bin/bdi_catalog.py`
- [x] Leitura ao vivo de 22/12/2026 comparada com o arquivo cru, com tempo e memória
- [x] Afirmações das páginas medidas em 27/11, 08/12, 22/12 e 23/12/2026

## Aberto

- O arquivo de renda variável de 23/12/2026 está quase vazio na B3 (3.759 negócios contra
  3.179.347 no boletim). O reader não tem como detectar; decisão do dono se quer uma guarda.
