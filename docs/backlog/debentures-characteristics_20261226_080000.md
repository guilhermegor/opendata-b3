# #387 — reader do registro de debêntures (Características de Debêntures, CSV)

Branch: `feat/387-debenture-register`. Closes #387.

## Checklist

- [x] Nenhum reader existente lê o registro: os dois de debêntures (`DebenturesBusiness`,
      `Repodebenture`) são negócios do BDI
- [x] Endereço do botão `Exportar CSV`, achado no bundle da página: `GET` sem parâmetros em
      `featuresDebenturesProxy/DebenturesCall/GetDownload`
- [x] Contrato de 11 colunas fixado do arquivo real (`bin/pin_contract_oracle.py`)
- [x] Reader, testes, fixture (linhas inteiras do arquivo real) e página de documentação
- [x] Leitura ao vivo comparada com o arquivo cru

## Diferenças entre o arquivo servido e o exemplo da issue

- O arquivo servido escreve `N°` (U+00B0); a issue traz `Nº` (U+00BA). O contrato segue o servido.
- Só a linha de cabeçalho termina em `;`; a issue diz que todas terminam. Os dois casos são lidos.
- O corpo da resposta é o CSV em base64.
