# #48 — fatores de ponderação (GL / GTSLine)

Branch: `feat/48-derivatives-consideration-factors`.

## Checklist

- [x] Base de largura fixa aceita layouts por largura de linha (`dict_fields_by_width`)
- [x] _Reader_, contrato e página de docs, com aviso de fonte descontinuada (docs e _log_)
- [x] Testes unitários com linhas reais de `GL260205` (84 e 86 caracteres)
- [x] Conferência contra arquivos reais: 2017-06, 2020-06, 2025-06, 2026-02

## Decisões

- O documento da página (`RILPrecOpcoesAjuste.xls`, 2008–2009) descreve outro arquivo; os dados
  prevalecem e o contrato é inteiramente inferido (`INFERIDO_*`), com a evidência no docstring.
- Downloads de 2008–2016 e depois de 05/02/2026 vêm vazios (ZIP de 22 bytes); o _reader_ levanta.
- Arquivos baixados tratados como não confiáveis: diretório próprio, só o membro de texto lido,
  nada executado, análise com `python -I`.
