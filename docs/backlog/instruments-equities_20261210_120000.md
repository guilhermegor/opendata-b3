# #202 — leitor da tabela InstrumentsEquities do BDI

Branch: `feat/202-instruments-equities`.

## Checklist

- [x] Contrato `BDI_INSTRUMENTS_EQUITIES` de coluna completa (31 colunas, na ordem da fonte)
- [x] `BdiInstrumentsEquitiesReader`: paginado até a página vazia, `?sort=TckrSymb`
- [x] Tipos explícitos: datas, `Int64`, `Decimal` (preço de exercício, fator de preço, valor de mercado)
- [x] Testes unitários com trechos da resposta real de 09/12/2026, sem rede
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md`, `bin/bdi_catalog.py` e `test_api_boundary.py` registrados
- [x] Reconciliação ao vivo (09/12, 18/11, feriado 20/11, sábado 05/12)

## Documento

Glossário "Cadastro de Instrumentos (Listados)" (`Glossario InstrumentsConsolidatedFile 2024.pdf`,
02/02/2024), o link que a própria resposta da API traz em `texts[].textPt`. O dono aprovou a issue
para rodar (2026-12-09); o PDF em si não foi relido nesta entrega, e o casamento dos 31 campos com o
glossário vem da lista de 52 campos já registrada no contrato irmão (#201). Confirmar na revisão.

## Medido ao vivo (10/12/2026)

- 09/12/2026: 71 958 linhas, 72 páginas (a última com 958), `pageCount` 72, `limitDate` `D-21`.
  18/11/2026: 83 727 linhas (84 páginas). 20/11 (feriado) e 05/12 (sábado): vazio.
- Tickers únicos por linha e ordenados; linhas com a largura do cabeçalho (31).
- Nenhuma coluna inteiramente nula; nulos parciais justificados na página de documentação.
- Nenhum `INFERIDO_`: todos os 31 campos estão no glossário.

## Decisões

- `EXRC_PRIC`, `PRIC_FCTR` e `MKT_CPTLSTN` são `Decimal`: a fonte mistura inteiro e decimal.
- Os indicadores ficam como texto minúsculo, como a fonte envia.
- `9999-12-31` é mantido como data (sentinela "sem fim").

## Concluído — mantido como registro

A lista de verificação está toda marcada.
