# #369 — endurecer o leitor da série de atualização contra mudanças de layout

Branch: `fix/369-harden-update-time-series`. Closes #369.

## Checklist

- [x] Nome de arquivo em branco (`ARQUIVOS_CLEARING_B3`) → `ContractError`
- [x] Largura verificada por linha; o erro cita a linha e o grupo
- [x] Aviso com o nome do grupo quando uma tabela não tem linhas de arquivo
- [x] Testes: linha curta, nome em branco, cabeçalho com quatro `<th>`, nome com dois `<span>`,
      URL e hash na proveniência
- [x] `_COLUMNS` derivado do contrato
- [x] Documentação da página atualizada
