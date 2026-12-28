# Notas de manutenção

O código e os arquivos de configuração não têm comentários (o gate `comment_budget` recusa todos,
com o baseline zerado em `comment_budget_baseline.txt`).
Esta página guarda o porquê das escolhas que não se veem no próprio arquivo. O fluxo de PR, os
releases, a publicação da documentação e a proteção do repositório estão em
[Contribuindo](contributing.md).

## Workflows do GitHub Actions

### Testes e lint (`tests.yaml`)

- O `lint` é um job separado para emitir um check run que o PR gate enxerga. O eixo `lint` do gate
  casa prefixos de nomes de check run (`Ruff`, `mypy`, `lint`); quando esses passos viviam dentro da
  matriz de testes, o check não existia, o eixo ficava pendente para sempre e o auto-merge nunca era
  ligado.
- O `lint` roda no piso do `requires-python`: o `target-version` do ruff e o `python_version` do mypy
  fixam a semântica analisada.
- O `poetry check --lock` roda sempre, antes do restore do cache. Um lock velho falha em vez de ser
  regenerado: `rm -f poetry.lock && poetry lock` re-resolve cada dependência para a última versão
  dentro da faixa, e a CI passaria a testar um conjunto que ninguém revisou. Uma mudança de versão
  não invalida o lock; só uma mudança de dependência.
- O cache guarda só o `.venv` e a chave inclui o `poetry.lock`. Cachear o lock deixava o cache
  restaurado sobrescrever o lock commitado.
- A CI roda os gates como passos explícitos, não via pre-commit: um gate que só está no pre-commit
  é contornado por quem pula os hooks.
- O `ruff format --check` é separado do `ruff check`: código não formatado também reprova.
- O mypy roda de dentro de `src/`, para haver uma única base de pacote.
- A sincronia da descrição roda sem token, então o campo About do GitHub não é comparado: uma
  configuração do repositório não deve reprovar um PR.
- O `actionlint` não é dependência de desenvolvimento, porque o `actionlint-py` só publica um sdist
  que baixa o binário no build. O checksum é conferido antes da extração e `LINT_ACTIONS_REQUIRED`
  transforma o "ausente, pula" local em falha.
- O gitleaks e o actionlint são baixados com versão e SHA-256 fixos.
- Na matriz de testes, o download recusado de uma perna não cancela as outras. O checkout traz o
  histórico inteiro, porque o gate de work-ledger precisa do `merge-base(HEAD, default)`.
- O macOS traz o bash 3.2; os scripts de `bin/` usam `declare -A` e `mapfile`, por isso o workflow
  instala um bash novo.
- O pytest de integração tolera o código 5 ("nenhum teste coletado"); uma falha real (código 1)
  reprova.
- O piso de cobertura (`.coveragerc`, `fail_under`) vale em todo PR. O badge só é gerado em `main` e
  em tags, com `--local`, para que uma falha de DNS do `img.shields.io` não derrube nem pule um
  release.

### Releases (`release-pypi.yaml` e `release-test-pypi.yaml`)

- A suíte completa roda dentro do próprio workflow antes do build; nenhum input do formulário a
  dispensa.
- O passo do lock fica antes do passo que reescreve o `pyproject.toml`, para validar a mesma árvore
  que um desenvolvedor confere.
- A versão é carimbada por `POETRY_DYNAMIC_VERSIONING_BYPASS`, sem criar tag local: numa nova
  execução, a tag `v<versão>` criada antes pelo job do GitHub Release colidiria
  (`fatal: tag already exists`).
- O GitHub Release existe só no workflow do PyPI, então o ensaio no Test PyPI nunca o exercita.
  Compare os dois workflows ao editar.
- A tag do release aponta o commit construído; sem isso o GitHub cria a tag no HEAD do branch padrão
  na hora do release (aconteceu na v0.5.9).
- Os artefatos são listados pelo nome, nunca `dist/*`: o `dist/.keep` tem 0 byte, a API recusa um
  asset vazio e o release fica como rascunho, sem tag.
- O gate de 1.0.0 (issues abertas sem `post-1.0`, costuras inalcançáveis) existe só no release real.

### Documentação (`docs.yaml` e `deploy-docs.yaml`)

- O `concurrency` do deploy não cancela a execução em andamento: um `mike` pela metade deixaria o
  `gh-pages` inconsistente.
- Sem input de versão e sem nenhuma tag (push antes do primeiro release) o deploy é pulado.
- O alias de versão passa ao shell por variável de ambiente, nunca por `${{ }}` dentro do `run:`,
  para uma versão malformada não injetar comandos.
- O `CHANGELOG.md` é regenerado no build para o include `--8<--` da página de histórico resolver.

### PR gate (`pr-gate.yaml`)

- O gate roda só em `pull_request` e no backfill manual. `workflow_run` só dispara a partir do
  arquivo do branch padrão, então não valeria no PR que o introduz; o gate consulta os checks até
  terminarem.
- O único uso de `workflow_run` é o job `retrigger`: quando "Run Tests" dura mais que a janela do
  gate, ele roda o gate de novo uma vez.
- `labeled` e `unlabeled` estão nos eventos para `do-not-merge` valer na hora.
- `contents: write` é exigido por `enablePullRequestAutoMerge`; com `read` a mutação falhava em todo
  PR com o erro "Resource not accessible by integration", e o gate ainda reportava
  `eligible=True`.
- Um novo push cancela o gate anterior, para dois gates não disputarem o mesmo comentário.
- Um gate que esgota a janela sai com 0 e publica `gate:pending`; o estado é lido do label, nunca da
  conclusão do run.
- O backfill consulta cada PR uma vez; um PR com checks pendentes volta para o próprio run de
  `pull_request` (janela de 20 minutos).

### Reconciliador (`pr-reconcile.yml`)

- Um merge feito pelo auto-merge nativo não fecha a issue de `Closes #N` nem apaga o branch: a única
  variável é quem fez o merge. Os branches do Dependabot somem porque o próprio Dependabot os apaga,
  o que escondia o defeito.
- O caminho `pull_request: [closed]` é rápido, mas também é suprimido num merge de bot (medido: um
  merge às 11:16:08Z não gerou run). O `schedule` diário é o conserto real.
- O job tem token de escrita, por isso faz checkout do branch padrão, não da head do PR.

### Drift de contrato (`contract-drift.yaml`)

- Roda semanalmente e não bloqueia nada: uma queda da B3 e um drift real seriam iguais num check
  vermelho. O resultado é uma issue única por varredura, achada por um marcador no corpo.
- Os testes bloqueiam a rede de propósito, então essa verificação não poderia rodar neles.
- O cron é `23 5 * * 1` (UTC), em minuto ímpar para fugir dos picos. O GitHub desliga um `schedule`
  após cerca de 60 dias sem push; `workflow_dispatch` roda sob demanda.
- A varredura do catálogo usa só a biblioteca padrão, sem Poetry.

### Fontes sem dados (`source-liveness.yml`)

`bin/check_source_liveness.py` pergunta se as fontes dos leitores ainda publicam. Não bloqueia
nada e nunca roda em PR; o resultado é uma issue única (label `source-liveness`).

| Resultado | Significado | O que fazer |
|---|---|---|
| `ok` | há dados numa data recente | nada |
| `stale` | já teve dados numa execução anterior e agora não tem | conferir na B3 |
| `missing` | o endereço sumiu ou nunca se viu dado | conferir o endereço e a página da B3 |
| `returned` | uma fonte descontinuada voltou a responder | retirar o aviso do leitor |
| `discontinued` | já conhecida; o leitor avisa ao rodar | nada |
| `inconclusive` | fora do horário, sem pregão, host inteiro fora, timeout ou runner bloqueado | nada |

Se a fonte morreu de fato, ponha o aviso na página do leitor e um aviso em tempo de execução
(`log_message` com nível `warning` antes da requisição, como no leitor `GL`): é desse aviso que a
verificação deduz o que está descontinuado, sem uma segunda lista.

- As fontes vêm dos próprios leitores: cada um é construído e lido com o `OpenerDirector.open`
  interceptado, e a primeira requisição que ele enviaria é repetida pela verificação. Um leitor
  novo entra sozinho; um argumento obrigatório novo pede um valor em `_SAMPLE_ARGUMENTS`, e o
  teste falha até lá.
- O status HTTP não basta: o download da "Pesquisa por pregão" nunca responde 404, só um ZIP vazio
  de 22 bytes. Só o começo da resposta é lido.
- Uma resposta vazia é perguntada de novo em até três datas: uma semana antes, o primeiro pregão do
  mês (arquivos mensais) e, nas tabelas do BDI, o intervalo de 31 dias.
- O dia sem pregão vem do serviço de cotações da B3, que ainda mostra a data anterior; o último
  pregão é o último dia com o arquivo `PR`.
- Um host em que nenhuma fonte tem dados é tratado como fora do ar. Um host com uma só fonte não
  tem com o que ser comparado.
- O schedule é mensal (dias 2 a 6). O GitHub atrasa crons em horas (medido: de 8 a 17 horas), por
  isso há dois horários, 05:23 e 13:23 UTC; o segundo sai se o primeiro já concluiu no dia.
- Três resultados ruins seguidos, em dias diferentes, abrem a issue. Se um mês não juntar três, a
  contagem segue no mês seguinte.
- O estado vai num artifact (90 dias). Perdido, a contagem recomeça: o aviso atrasa, nunca é
  inventado, e uma fonte que era `stale` aparece como `missing`.
- Só vale artifact criado a partir da `main` deste repositório (um PR de fork pode subir um com o mesmo nome), e uma restauração que falha não para a verificação.
- `--session-date AAAA-MM-DD` roda as sondas fora do horário, sem salvar estado nem abrir issue.

### Outros workflows

- Em `assertion-weakening.yml`, `pr-body-template.yml`, `pr-title-conventional.yml`, `docs.yaml` e
  `tests.yaml`, um novo evento do mesmo PR cancela o anterior.
- `tests.yaml` não declara `outputs`: quem chama lê `needs.<job>.result`.
- `review-threads-relay.yml`: um run do mesmo repositório já carrega o número do PR; só o de um fork
  precisa consultá-lo.
- A action `install-poetry` tem retry próprio na instalação, porque o índice também pode responder
  503.

## Dependabot e CodeRabbit

- `.github/dependabot.yml` faz atualizações de versão; as de segurança são uma opção do repositório
  (`poe enable_security`).
- `versioning-strategy: lockfile-only` atualiza o lock sem reescrever as faixas do `pyproject`: a CI
  testa algo próximo do que o consumidor instala.
- Atualizações minor e patch vêm num único PR; majors vêm sozinhos. Trave a linha major de uma
  dependência cuja major seja uma decisão de suporte (o pandas é testado em 2.x e 3.x).
- Sem `labels:` de propósito: o `bin/pr_gate.py` é o dono dos rótulos, e o Dependabot comenta um
  erro em cada PR quando o rótulo declarado não existe.
- `.coderabbit.yaml`: as convenções estão nos arquivos AGENTS.md; a revisão de um PR já mergeado é
  concluída e vira issues; o texto gerado fica fora da descrição do PR; e uma ferramenta só é
  desligada lá quando o repositório já a roda.

## pre-commit

- `no-commit-to-branch` é a versão com remote; um scaffold offline a troca por um hook local.
- Fixtures são bytes externos literais: não normalize espaços nem fim de linha nelas.
- Os arquivos de `.vscode/` são JSONC, por isso ficam fora do `check-json`.
- O ruff format não formata Markdown (o 0.17 passaria a formatar).
- O `pydocstyle` roda só `D412` e `D417`, as duas verificações que o ruff não cobre.
- Os testes com cobertura rodam no `pre-push`, não a cada commit; o piso vem do `.coveragerc`.
- O badge usa `genbadge`; o `coverage-badge` importa o `pkg_resources`, removido do setuptools 81.
- `check_rmw_race`, `check_env_docs_sync` e `check_coverage_floor` existem em `bin/` mas não são
  ligados: não há nada neste layout para eles examinarem.

## Configuração de ferramentas

- `ruff.toml`: `target-version` acompanha o piso do `requires-python`. O motor de tipos em
  `_internal/utils/typing` fica fora do lint por ser metaprogramação. `E701` não é ignorado, porque o
  `ruff format` expandiria a linha de qualquer jeito. Os leitores crus do pandas são banidos para
  toda leitura passar por `utils/tabular_reader`, e `FileContract` só é construído em
  `config/contracts/`.
- `mypy.ini`: o piso é igual ao do `requires-python` (`test_py_floor_gate.py`); cada dependência sem
  tipos ganha a própria seção, para uma nova ser notada.
- `pyproject.toml`: a versão é um stub preenchido pela tag; `beartype` é dependência principal porque
  o código da biblioteca o importa; o `ruff` de desenvolvimento acompanha o do pre-commit; o
  `openpyxl` é carregado pelo pandas pelo nome e o `numpy` vem com o pandas, com fallback na
  importação (por isso as exceções do deptry). O `python -m build` é necessário para a versão
  dinâmica; o `poetry build` desconsidera o backend.
- `.coveragerc`: os helpers de `_internal/` vêm de um template e são testados lá.
- `.codespellrc`: os `skip` e a lista de palavras em português valem para o `poe lint` e o
  pre-commit. O padrão de `*-lessons.md` é pelo nome do arquivo, porque `codespell .` produz
  caminhos `./docs/…`. Amplie a lista de palavras, nunca pule um arquivo de código.
- `.editorconfig`: tabs em shell e SQL (padrão do shfmt e do sqlfluff), 4 espaços em Python, 2 em
  web e YAML (YAML proíbe tab). Em Markdown o espaço final é quebra de linha.
- `.gitattributes`: scripts de shell e fixtures comparadas byte a byte ficam em LF mesmo no Windows.
- `.sqlfluff`: o templater de placeholders aceita o `?` do DB-API; as regras de estilo ficam de fora
  e as de correção ficam.
- `.shellcheckrc`: a severidade é passada por quem chama; o `SC1091` é desligado porque
  `lib/common.sh` é resolvido em tempo de execução.
- `mkdocs.yml`: `exclude_docs` usa a sintaxe do `.gitignore`, sem comentário no fim da linha (ele
  viraria parte do padrão). Ficam fora do site os backlogs, as notas de design, os guias
  `AGENTS.md`/`CLAUDE.md`, as lições e o log de checkpoints.
- `.gitignore`: `dist/.keep` é versionado; `coverage.svg` também, `coverage.xml` não; o CA
  corporativo e os arquivos `.env` nunca são commitados.

## Ruleset (`bin/enable_repo_rules.sh`)

- `REQUIRED_CHECKS` foi preenchido com os checks que reportaram num PR comum (#115) e num do
  Dependabot (#1); um nome que nunca reporta bloqueia todo PR.
- O check `CodeQL` sai `neutral` num PR do Dependabot; quem cobre esses PRs é a regra
  `code_scanning`. `Analyze (python)` e `Analyze (actions)` ficam de fora porque só existem em PRs
  comuns.
- O script lê cada configuração de volta: uma chamada bem-sucedida não prova que a mudança valeu.

## Scripts de `bin/`

- `lib/bootstrap.sh`: `CA_BUNDLE_PEM` é exportado em quem chama `build_union_ca_bundle`, porque ela
  roda num subshell, que descartaria a variável.
- `lib/ca_bundle.py`: a cópia do `certifi` que vem no pip é o fallback, porque atrás do proxy o
  `certifi` não pode ser instalado antes de o CA estar configurado.
- `pr_reconcile.sh`: o token do workflow não escreve em outro repositório; `matching-refs` responde
  lista vazia para um branch já apagado, então só uma falha real sai com código diferente de zero,
  e uma falha de API ou de push reprova o run no final.
- `dependabot_auto_merge.sh` respeita o mesmo label de opt-out do `pr_gate.py`.
- `check_logo_sync.sh`: o logo e o favicon do tema são um recorte quadrado da foto, então só a
  existência deles é conferida.
- `check_docstrings.py` olha só o último nome da anotação de retorno, para `t.NoReturn` e
  `typing_extensions.Never` contarem.
- `check_review_threads.py`: um aviso de recusa do revisor imprime o intervalo que teria lido, por
  isso é descartado antes de qualquer caminho de aprovação.
