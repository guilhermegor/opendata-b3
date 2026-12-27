# #263 — fatia C: ligar os gates do template

Branch: `chore/263-wire-template-gates`, empilhada sobre `chore/263-bin-gates-sync`.

## Checklist

- [x] `specs-structure` e `required-checks-sync` ligados, no pre-commit e no job `lint`
- [x] `docs drift`, `docs gap`, `dynamic version stub` e `template residue` espelhados no CI
- [x] `bin/required-checks.txt` passa a listar os checks obrigatórios do ruleset

## Fora, por não haver o que verificar aqui

- `check_rmw_race` (sem ORM), `check_sql_guards` (sem SQL), `check_env_docs_sync`
  (sem `.env.example`), `check_coverage_floor` (olha `src/capabilities/`), gates de migração.

## Fora, por outro motivo

- `check_comment_language`: ainda acusa comentários antigos.
- Gates do #348 e perguntas em aberto para o dono.
