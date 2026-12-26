# #54 — prêmio de referência de opções

Branch: `feat/54-option-reference-premium`.

## Checklist

- [x] Contrato, _reader_ e página de docs de `equities_option_reference_premiums`
- [x] Contrato, _reader_ e página de docs de `derivatives_market_option_reference_premium` (`RE{aammdd}.ex_`)
- [x] Testes unitários com linhas reais de `PE261204`
- [x] Conferência contra o arquivo real (63.678 opções, nenhuma coluna nula)

## Decisões

- Código do arquivo `PE{aammdd}.ex_` descoberto por sondagem; o layout é
  `Premio-de-Acoes.xlsx`. O arquivo de derivativos (`RE{aammdd}.ex_`) segue `Premio.xls`, de largura fixa.
- O sétimo campo é `VOLATILIDADE_POR_PRECO_EXERCICIO`, o rótulo do documento da B3.
