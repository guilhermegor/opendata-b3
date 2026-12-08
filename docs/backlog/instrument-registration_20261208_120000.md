# #200 — leitor da tabela InstrumentRegistration do BDI

Branch: `feat/200-instrument-registration`.

## Checklist

- [x] Contrato `BDI_INSTRUMENT_REGISTRATION` de coluna completa (18 colunas, na ordem da fonte)
- [x] `BdiInstrumentRegistrationReader`: paginado até a página vazia, `?sort=TckrSymb`
- [x] Tipos explícitos: datas, `Int64`, `Decimal`, texto para o número de série
- [x] Testes unitários com trechos de respostas reais (linhas mais largas que o cabeçalho, série com zero à esquerda, vencimento em 2999)
- [x] Página de documentação, `index.md`, `mkdocs.yml`, `README.md` e `bin/bdi_catalog.py` registrados
- [x] Base `_base_bdi_reader.py`: `dtype=object` ao montar o `DataFrame`, em commit próprio, com teste de regressão

## Documento

Glossário "Cadastro de instrumentos (Balcão)", 20/08/2025 (`Glossarios_Cadastro_balcao.pdf`),
confirmado pelo dono. Conferido com respostas ao vivo de 12/11 a 07/12/2026: os mesmos 18 campos, na
mesma ordem e com o mesmo significado. Diferem só a grafia e o tipo de alguns valores, documentados
na página da API.

## Medido ao vivo (08/12/2026)

- A tabela tem dados a partir de 09/11/2026 e vazia antes; `limitDate` vem vazio. Vazios também:
  20/11 (feriado), fins de semana e 04/12/2026.
- 270 485 linhas em 07/12/2026 (271 páginas), 272 512 em 12/11, 10 000 em 17/11 e cerca de 60 000 em
  09/11. Cada página repete a lista de _tickers_ do pregão (cerca de 3,9 MB).
- O _ticker_ é único por linha em 07/12/2026; a ordem padrão não é por _ticker_, por isso o
  `?sort=TckrSymb`.
- Nenhuma coluna inteiramente nula nas 11 000 linhas lidas; colunas nulas por tipo de instrumento
  estão na página da API.
- Série com zero à esquerda (`0160`): mantida como texto.

## Decisões

- O glossário diz "numérico" para o número de série; a fonte envia texto com zeros à esquerda, e
  foi mantido como texto.
- Grafias do indexador, tipo de emissão e oferta diferem do glossário (acento, caixa, `-`): publicadas
  como a fonte envia.

## Correção na base (código já publicado)

A base lia as linhas com `pd.DataFrame(...)`, e uma coluna só de inteiros e `null` virava `float64`
(`96` virava `96.0`), que o `apply_dtypes` recusa. Com a tabela real, `read()` falhava em
`INDEXER_PERCENTAGE`, `ADDITIONAL_FEE` e `CALCULATION_BASIS`. Corrigido com `dtype=object`, num commit
`fix(daily_bulletin)` à parte, com um teste de regressão em `test_base_bdi_reader.py`. O defeito
atingia qualquer tabela do BDI com uma coluna decimal de inteiros e `null`.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
