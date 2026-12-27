# #263 — o que falta para alinhar com o template `lib-minimal`

Branch: `chore/263-template-guidance-and-retry`. Medido em 2026-12-26 contra o BlueprintX
v5.0.17 (`9df9e2a5`). `blueprintx_commit` no carimbo só avança depois da última fatia.

## Checklist

- [x] Fatia B: guias, sobras do scaffold e ajustes de editor
- [x] Fatia D: esperas inválidas recusadas em `RetryPolicy`
- [x] Fatias A, C e E registradas abaixo, à espera de #320, #412 e #348

## Fatias pendentes

- **A** (depois de #348): sincronizar os gates de `bin/` e seus testes, incluindo o gate de
  docstrings mais estrito.
- **C** (depois de #348): ligar os gates sem dívida e portar os passos que faltam no `tests.yaml`.
- **E** (depois de #320 e #348): `mypy.ini` estrito (18 erros hoje).

## Divergências mantidas, e por quê

- **Workflows:** nomes `.yaml` e jobs `lint` / `Run Automated Tests (<os>)` são checks
  obrigatórios; alguns workflows daqui estão à frente do template.
- **docs/ e CONTRIBUTING.md:** pt-BR na raiz (#340, #272); o template é em inglês.
- **Configs** (`.codespellrc`, `.coderabbit.yaml`, `.gitattributes`, `.layer-policy.yaml`,
  `.review-bots.yaml`, `.greptile/`): conteúdo próprio deste repositório.
- **Comentários** de `.coveragerc`, `.pydocstyle`, `.shellcheckrc` e `.sqlfluff` explicam
  escolhas locais; o exemplo de `.sqlfluffignore` do template cita pastas que não existem aqui.
- **`_internal/utils`:** readers e seams têm desenho próprio; exemplos e seams sem uso ficam fora.
- **Aguardam o dono:** regras PL/PT do ruff, `enable_repo_rules.sh`, `check_registry_order`,
  `check_docs_boundary` e os workflows `coderabbit-trigger`, `review-retry` e `publish-badge`.

A tabela por arquivo é gerada por `bin/template_update.py` (sem `--apply`, com um checkout do
BlueprintX em `--blueprintx-root`); a classificação está descrita na seção acima.

## Encerramento (2026-12-27)

As fatias A (#422), C (#426) e a do ruff entraram, e o carimbo avança para o v5.0.17. O dono decidiu
ficar sem `check_registry_order`, `check_docs_boundary` e os workflows `coderabbit-trigger`,
`review-retry` e `publish-badge`. Os gates que acharam dívida são da #348.
