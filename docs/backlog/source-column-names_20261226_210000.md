# #320 — nomes das colunas seguem os identificadores da fonte

Branch: `refactor/320-source-column-names`.

## Checklist

- [x] Regras em `contracts/AGENTS.md` e `docs/contributing.md`, com a exceção do BDI e a das
      preposições
- [x] `search_trading_session`: leitores de texto, lista de instrumentos negociáveis,
      `list_factors` e metadados do layout
- [x] `market_files`: série de atualização da pesquisa por pregão
- [x] Seis leitores do BDI: nomes mantidos, identificador da B3 ao lado da coluna nas páginas
- [x] Mesmos quadros nas _fixtures_, antes e depois, a menos dos nomes
- [ ] Carteiras teóricas (chaves do JSON): depois do #412

## Decisões

- Quebra de compatibilidade sem _alias_: sai numa versão _minor_, com a tabela antigo → novo nas
  notas da _release_.
- Lista de instrumentos negociáveis: o cabeçalho é convertido antes da leitura, e o contrato
  passa a listar os nomes publicados.
