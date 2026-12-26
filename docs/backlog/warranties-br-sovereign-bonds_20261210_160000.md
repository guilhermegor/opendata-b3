# #106 — títulos públicos federais aceitos em garantia (`warranties`)

Branch: `feat/106-warranties-br-sovereign-bonds`.

## Checklist

- [x] Fonte localizada: página estática _Garantias aceitas_ + ZIP com a planilha; sem navegador
- [x] Seção `warranties` e contrato `WARRANTIES_BR_SOVEREIGN_BONDS` (layout inferido do conteúdo real)
- [x] `WarrantiesBrSovereignBondsReader` sobre a porta `IngestionReader`, sem `date_ref`
- [x] Limpeza da planilha: espaços e tabulações, datas do Excel e `dd/mm/yyyy` juntas, linhas repetidas mantidas
- [x] Testes unitários offline (link, datas, colunas fora do contrato, aba errada, dois `.xlsx`)
- [x] Páginas de documentação, navegação do `mkdocs.yml` e seção do `README.md`
- [x] Conferência contra a fonte real: 223 linhas, nenhuma coluna toda nula
- [ ] Linha `warranties` em `docs/api/index.md` (fora da superfície desta issue)
- [ ] Export da seção em `src/opendata_b3/__init__.py` e deriva de contrato (fora da superfície)

## Decisões

- **Sem navegador.** O link do ZIP é achado pelo texto da âncora (o XPath do `stpstone` quebra
  quando a página ganha um bloco) e resolvido contra a URL da página.
- **Mesmo ZIP para o #107.** A planilha tem as abas `Títulos Públicos Federais` (#106) e
  `Títulos Internacionais` (#107); a fonte do #108 não foi investigada aqui. As
  funções `find_workbook_zip_url` e `normalize_sheet` ficam no módulo do #106; o #107 pode
  extraí-las para uma base `_base_warranties_reader.py` ao nascer.
- **Retrato do momento.** Nem a página nem a planilha trazem data: não há `date_ref` nem histórico.
- **Nomes.** Rótulos da planilha em `UPPER_SNAKE` (`SUB_TIPO`, `IDENTIFICADOR_DA_GARANTIA`), no lugar
  de `SUBTIPO`/`IDENTIFICADOR_GARANTIA` do `stpstone`. `NOME_PLANILHA`, `NOME_PASTA_TRABALHO` e
  `URL_HREF` saíram: o primeiro é fixo e o último é a coluna `url` da proveniência.
- **Identificadores em texto.** `ID` (até 12 dígitos, às vezes com tabulação no início) e
  `IDENTIFICADOR_DA_GARANTIA` (inteiro ou texto na mesma coluna) são `str`; nada é decimal.
- **Linhas repetidas.** `ID` e `ISIN` repetem na fonte (seis linhas em 10/12/2026); nada é removido.
- **Coluna nova na fonte** é mantida como texto; só coluna ausente ou renomeada falha com `ContractError`.

## Em aberto

- A lista guarda títulos já vencidos (`VENCIMENTO` a partir de 01/01/2026 em 10/12/2026). A
  biblioteca não filtra; cabe a quem consome.
