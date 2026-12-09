# #332 — tag do GitHub Release apontava para o HEAD da main, não para o commit publicado

Branch: `fix/332-release-tag-target`.

## Checklist

- [x] Confirmar que `target_commitish` não existia na origin/main
- [x] `Create GitHub Release` passa `target_commitish: ${{ github.sha }}`, com comentário do motivo
- [x] actionlint e check-yaml passam

## Decisões

- Sem `target_commitish`, o GitHub cria a tag ausente no HEAD da branch padrão no momento do
  release; um push na main entre o dispatch e esse passo etiqueta um commit nunca publicado
  (ocorreu na v0.5.9).
- Só o `release-pypi.yaml` muda: o passo de GitHub Release não existe no `release-test-pypi.yaml`.

Concluído: mantido como registro.
