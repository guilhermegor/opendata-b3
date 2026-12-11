# #201 — leitor da tabela InstrumentsDerivatives do BDI

Branch: `feat/201-instruments-derivatives`.

## Checklist

- [x] Contrato `BDI_INSTRUMENTS_DERIVATIVES` de coluna completa (39 colunas, na ordem da fonte)
- [x] `BdiInstrumentsDerivativesReader`: paginado até a página vazia, `?sort=TckrSymb`
- [x] Tipos explícitos: datas, `Int64`, `Decimal` (multiplicador, quantidade, pontos, preço de exercício)
- [x] Testes unitários com trechos da resposta real de 09/12/2026, sem rede
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md`, `bin/bdi_catalog.py` e `test_api_boundary.py` registrados
- [x] Reconciliação ao vivo (09/12, 18/11, feriado 20/11, sábado 05/12)

## Documento

Glossário "Cadastro de Instrumentos (Listados)" (`Glossario InstrumentsConsolidatedFile 2024.pdf`,
02/02/2024), o link que a própria resposta da API traz em `texts[].textPt`. A issue pediu confirmar o
documento com o dono antes de escrever; o dono aprovou a issue para rodar (2026-12-09), e o PDF é o
mesmo já listado em `contracts/AGENTS.md` como o glossário do arquivo consolidado. Confirmado pelo
dono em 2026-12-10: o glossário `Glossario InstrumentsConsolidatedFile 2024.pdf` é a fonte do
layout de #353/#354.

## Medido ao vivo (10/12/2026)

- 09/12/2026: 9 500 linhas, 10 páginas (a última com 500), `pageCount` 10, `limitDate` `D-21`.
  18/11/2026: 9 445 linhas. 20/11 (feriado) e 05/12 (sábado): vazio.
- Tickers e ISIN únicos por linha. A ordem padrão já é por ticker; o `?sort=TckrSymb` devolve os
  mesmos bytes.
- Linhas com a largura do cabeçalho (39); nenhuma coluna inteiramente nula em 09/12 nem em 18/11.
- O glossário tem 52 campos; a tabela serve 39, todos definidos nele (nenhum `INFERIDO_`).

## Decisões

- `MTRTY_DT_TRGT_PT` (pontos no vencimento, apesar do nome), `CTRCT_MLTPLR`, `ASST_QTN_QTY` e
  `EXRC_PRIC` são `Decimal`: a fonte mistura inteiro e decimal na mesma coluna.
- Os indicadores ficam como texto, com a grafia da fonte (`True`/`true`).

## Concluído — mantido como registro

A lista de verificação está toda marcada.
