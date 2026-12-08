# #54 — prêmio de referência de opções

Branch: `feat/54-option-reference-premium`.

## Checklist

- [x] Contrato, _reader_ e página de docs de `derivatives_market_option_reference_premium`
- [x] Testes unitários com linhas reais de `PE261204`
- [x] Conferência contra o arquivo real (63.678 opções, nenhuma coluna nula)

## Decisões

- Código do arquivo `PE{aammdd}.ex_` descoberto por sondagem; o layout `Premio.xls` descreve largura
  fixa, mas o arquivo real é delimitado por `;`. Segue-se o arquivo, com os rótulos do documento.
- O sétimo campo, sem rótulo na B3, vira `INFERIDO_VOLATILIDADE` (hipótese não confirmada).
