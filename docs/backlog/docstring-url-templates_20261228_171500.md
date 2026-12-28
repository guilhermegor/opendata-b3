# Verificador de links: endereços com data ou parâmetro (#436)

- [x] `bin/test_urls_docstrings.sh` não testa mais a metade de um endereço cortado em
  `<AAAA-MM-DD>` ou `{yymmdd}`
- [x] Um link de verdade na mesma linha continua sendo testado
- [ ] Levar a correção ao template (guilhermegor/blueprintx#1465, mesmo arquivo)
