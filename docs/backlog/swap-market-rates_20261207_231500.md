# #56 — taxas de mercado para swaps

Branch: `feat/56-swap-market-rates`.

## Checklist

- [x] Base `_base_pregao_fixed_width_reader` para os arquivos `.ex_` de largura fixa
- [x] _Reader_, contrato e página de docs de `derivatives_market_swap_market_rates`
- [x] Testes unitários da base e do _reader_, com linhas reais de `TS261204`
- [x] Conferência contra um arquivo real (30.589 registros, nenhuma coluna toda nula)

## Decisões

- O `.ex_` é um ZIP com um executável (stub `MZ`) e outro ZIP anexado. O `zipfile` o lê em
  memória; nada é executado nem gravado em disco.
- O sinal da taxa é fundido ao valor e a coluna do sinal não é emitida.
- As posições vêm do documento `TaxaSwap.xls`, em base 1 e inclusivas, como no original.
- A base lê o texto inteiro em memória; arquivos muito maiores pedem leitura em fluxo.
