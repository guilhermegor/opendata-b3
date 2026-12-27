# **Contribuindo**

Tudo o que você precisa para desenvolver, testar e publicar esta biblioteca.

> **Veja também:** [Uso](usage.md) · [Referência da API](api/index.md) · o `CONTRIBUTING.md` na
> raiz do repositório contém a política oficial de branch/PR e de mensagens de commit.

---

## Preparando o ambiente de desenvolvimento

Os comandos são tarefas do [poe](https://poethepoet.natn.io/), chamadas por `bin/poe_exec.sh`, que
encontra o poe sem precisar ativar o ambiente virtual (inclusive no Git Bash do Windows).

```bash
bash bin/venv.sh            # cria o .venv e instala as dependências, inclusive o poe
bash bin/poe_exec.sh init   # semeia o .env, instala os hooks e configura o repositório
bash bin/poe_exec.sh        # lista todas as tarefas
```

O `init` compõe `ensure_env` (semear `.env`), `venv` (criar o virtualenv do Poetry, instalar
**todas** as dependências, incluindo dev + docs) e `precommit` (instalar os hooks do git). O Poetry
é instalado automaticamente se estiver ausente.

## Testes e lint

```bash
bash bin/poe_exec.sh unit_tests          # poetry run pytest tests/unit/
bash bin/poe_exec.sh integration_tests   # poetry run pytest tests/integration/
bash bin/poe_exec.sh lint                # ruff + mypy + codespell + pydocstyle + gates de shell/sql/yaml
```

A CI roda os mesmos gates em cada pull request; mantenha-os verdes localmente antes de dar push.

### Execuções obsoletas são canceladas

Um novo push em um pull request cancela a execução anterior de `tests.yaml`, `docs.yaml`,
`assertion-weakening.yml`, `pr-body-template.yml` e `pr-title-conventional.yml`: só o resultado do
último commit decide o merge, e as execuções obsoletas ocupavam as vagas de macOS. Push em `main`,
tags, `workflow_dispatch` e a chamada de `tests.yaml` pelos workflows de release têm um grupo de
`concurrency` próprio (o `run_id`) e nunca são cancelados.

## Idioma da documentação

O `README.md`, o `CONTRIBUTING.md` e as páginas publicadas de `docs/` são escritos em português do
Brasil, o idioma declarado em `theme.language` no `mkdocs.yml`. O `bin/check_docs_language.py`
reprova um parágrafo em outro idioma; para uma exceção, escreva `docs-lang:ok` no parágrafo.

A descrição do projeto é uma só no `pyproject.toml`, no `mkdocs.yml` e no campo _About_ do GitHub. O
`bin/check_description_sync.sh` confere as três (o _About_, só com `GH_TOKEN` definido).

## Nomes das colunas

O nome da coluna segue o identificador da própria fonte, na língua da fonte. Nunca traduza nem
invente um nome.

- **API JSON, XML BVBG e CSV com tags FIX:** o identificador da fonte em `UPPER_SNAKE`
  (`TckrSymb` vira `TCKR_SYMB`, `SecurityIDSource` vira `SECURITY_IDSOURCE`). Num caminho XML vale
  a abreviação que o layout UP2DATA da B3 dá ao campo. Chave JSON que existe no cabeçalho
  e nas linhas ganha o prefixo `HEADER_` na do cabeçalho (`HEADER_THEORICAL_QTY`).
- **TXT posicional e página web,** que não têm identificador: `UPPER_SNAKE` do rótulo em português
  do layout ou da página, sem acentos e **com as preposições** (`Limite de Liquidez` vira
  `LIMITE_DE_LIQUIDEZ`). `(+)` e `(-)` viram `MAIS` e `MENOS`; erros de grafia da B3 ficam.
- **Coluna inferida,** fora do layout da B3: prefixo `INFERIDO_` em fonte com rótulo em português,
  `INFERRED_` em fonte ISO. A página diz que a coluna não está no layout e mostra a evidência.
- **Exceção, identificador enganoso no BDI:** quando a B3 reaproveita um identificador com outro
  significado (`Sales` traz a participação das compras), a coluna diz o que contém e a página
  mostra o identificador da B3 ao lado dela. Vale para `BdiDiOver`, `BdiEconomicIndicators`,
  `BdiHistoricalExchange`, `BdiStock`, `BdiSharesInvesVolum` e `BdiSharesInvesVolumMonthly`.

## Fontes sem layout e fontes descontinuadas

- **Sem layout público:** o dado não deixa de ser publicado. Procure mais no site da B3; se não
  houver nada, infira o contrato a partir dos dados e mostre a evidência na página.
- **Descontinuada depois de publicada aqui:** o _reader_ continua no pacote, com um aviso na página
  e um _warning_ no log em tempo de execução. O layout histórico é validado contra os dados.

## Verificando o pacote construído

Antes de abrir um PR de release, confirme que o _wheel_ realmente constrói e importa — isto pega
erros de empacotamento (um `__init__` faltando, um subpacote `_internal/` não enviado) que os
testes na árvore de código nunca revelam:

```bash
bash bin/poe_exec.sh install_dist_locally    # python -m build → instala → smoke-import → reporta o wheel construído
```

## Publicando a documentação (versionada, via mike)

O site publicado é **versionado**: um consumidor fixado em um release mais antigo lê a documentação
*daquele release*, não a do HEAD. O [mike](https://github.com/jimporter/mike) mantém a árvore de
versões no branch `gh-pages` e o MkDocs-Material renderiza o seletor de versões.

Os workflows dividem o trabalho:

| Workflow | Gatilho | O que faz |
|---|---|---|
| `Docs - Strict Build Check` (`docs.yaml`) | todo push + PR | apenas `mkdocs build --strict` — pega links/nav quebrados antes de um release. **Nunca faz deploy.** |
| `Deploy Versioned Docs` (`deploy-docs.yaml`) | 3 pontos de entrada (abaixo) | faz o deploy com `mike deploy --update-aliases <X.Y> latest` |
| `Release to PyPI` (`release-pypi.yaml`) | release manual | após a publicação no PyPI ter sucesso, **chama** o `deploy-docs.yaml` com a versão publicada |

O `deploy-docs.yaml` tem **três gatilhos**:

1. **`workflow_call`** — o pipeline de release o invoca **depois** da publicação no PyPI, então o
   site anuncia a versão que de fato foi publicada.
2. **`workflow_dispatch`** — um mantenedor pode (re)deployar uma versão manualmente pela aba
   Actions (para semear o `gh-pages`, backfillar docs de uma versão já publicada, etc.).
3. **`push` em `main`** tocando `docs/**` ou `mkdocs.yml` (exceto `docs/backlog/**`, não publicado)
   — uma mudança **somente-docs** não gera release, então sem isto ela ficaria invisível até o
   próximo release re-rodar o mike. No `push` não há versão de entrada, então o deploy mira o slot
   `X.Y` da **tag de release mais recente** — atualizando-o no lugar, nunca criando um novo.

Observações:

- **A granularidade é `X.Y`** — `1.4.2` e `1.4.7` compartilham a entrada `1.4`; o alias `latest`
  sempre segue o release mais recente e é a versão padrão de aterrissagem.
- **Prereleases nunca movem o `latest`** — uma versão com sufixo (`1.2.3rc1`) constrói e publica,
  mas o job de deploy da documentação é pulado.
- **Deploys são serializados** (`concurrency: deploy-docs`) para que um refresh por `push` e um
  deploy por release não corram no `gh-pages`.

### Configuração única do Pages

O mike serve a partir do **branch `gh-pages`**, então o Pages precisa estar configurado como
*Deploy from a branch → gh-pages*. O `GITHUB_TOKEN` do workflow não pode mudar isso (é um token de
GitHub App sem direitos de admin do repositório), então faça-o com a sua própria autenticação do
`gh`:

```bash
bash bin/poe_exec.sh enable_pages
```

Isto já roda dentro de `poe init`, e é **idempotente e não bloqueante** —
avisa e continua se o `gh` estiver ausente/não autenticado, se nenhum remote resolver, ou se você
não for admin do repositório (um fork), então nunca quebra o `init`.

**A ordem importa:** o branch `gh-pages` não existe até o primeiro deploy de release criá-lo. Até
lá, o `enable_pages` deliberadamente deixa o Pages intocado (para que o site nunca aponte para um
branch vazio) e pede que você rode de novo. Então: faça o primeiro release, depois rode
`poe enable_pages` uma vez. Alternativa manual: *Settings → Pages → Build and deployment →
Source: Deploy from a branch → `gh-pages` / `/`*.

## Pull requests

1. Abra primeiro uma issue, usando o template de issue do repositório. Diga o que você quer mudar
   e por quê, e liste os arquivos que serão tocados. Para trabalhos não triviais, espere a issue
   ser aceita antes de escrever código.
2. Crie o branch a partir do branch padrão como `<type>/<issue-number>-<slug>` (por exemplo,
   `feat/42-user-authentication`), seguindo a política de prefixos (`feat/…`, `fix/…`, …).
3. Coloque `Closes #<N>` no corpo do PR para que a issue feche quando o PR for mergeado.
4. Preencha o template de PR por completo.
5. Garanta que os checks da CI (testes, lint, build da documentação) passem — eles são o gate de
   merge.

## Fazendo releases

Os releases são **guiados por tag e sem segredos** quando o projeto está conectado a um remote do
GitHub:

- A versão é a **tag do git** (via `poetry-dynamic-versioning`); o `pyproject.toml` guarda um
  _placeholder_ `0.0.0`. Não edite à mão. Dispare um release pela aba Actions
  (`Release to PyPI` / `Release to Test PyPI`, `workflow_dispatch` com a versão), ou dando push em
  uma tag `vX.Y.Z`.
- A versão publicada vem da última tag do git no formato `vX.Y.Z`. Em uma tag exata o build é
  limpo (`0.2.0`); builds fora de uma tag recebem uma versão de desenvolvimento PEP 440. Os
  workflows de release passam `POETRY_DYNAMIC_VERSIONING_BYPASS` para construir uma versão
  específica.
- Uma `version` editada à mão falha no hook de pre-commit `dynamic-version-stub`
  (`bin/check_dynamic_version_stub.py`): ela contradiz a tag e o índice de pacotes.
- O workflow de release roda a **suíte completa de testes** como gate rígido, constrói com
  `python -m build` e publica via **OIDC trusted publishing** (`pypa/gh-action-pypi-publish`) — sem
  `PYPI_TOKEN` armazenado.
- Um salto de 0.x para 1.0.0 passa antes pelo gate de lançamento (issues abertas sem o label
  `post-1.0` e módulos inalcançáveis bloqueiam a publicação). O caminho completo está em
  [Lançando a 1.0.0](releasing-1-0-0.md).
- O changelog é regenerado a partir das tags no momento do release/build (`poe changelog`
  localmente); a CI nunca faz commit do `CHANGELOG.md` de volta no branch padrão protegido.

### Configuração do mantenedor — trusted publisher (uma vez, antes do primeiro release)

Registre um **trusted publisher** em **ambos** [pypi.org](https://pypi.org) e
[test.pypi.org](https://test.pypi.org). Cada claim precisa bater exatamente com o workflow, senão o
upload falha com um `invalid-publisher` opaco:

| Claim | Valor |
|-------|-------|
| Owner / repository | seu `<owner>` / `<repo>` do GitHub |
| Workflow filename | `release-pypi.yaml` (PyPI) / `release-test-pypi.yaml` (Test PyPI) |
| Environment | `release-pypi` / `release-test-pypi` |
| PyPI **Project Name** | precisa ser igual ao nome da distribuição (`name` no `pyproject.toml`) |

Para o primeiríssimo upload o projeto ainda não existe — registre um **pending publisher** no nível
da conta (não nas configurações de um projeto existente). Publicar de um laptop em vez da CI é o
único caso que ainda precisa de um API token; o OIDC só funciona a partir do GitHub Actions.

### Escolhendo os alvos de publicação

O scaffold conecta os workflows de release para o registro público oficial (PyPI) e um registro de
staging (Test PyPI). Para publicar em uma fonte **privada / não oficial** — uma fonte git
(`pip install git+https://…`), um índice PEP 503 privado, ou (para ecossistemas que suportam)
GitHub Packages — configure a fonte do lado do consumidor no `pyproject.toml` com uma guarda de
prioridade explícita contra confusão de dependências (`priority = "explicit"` do `poetry`;
`pip --index-url`, nunca `--extra-index-url`).

## Marca do site de documentação

A imagem de capa fica em `docs/assets/hero.jpg` (cópia em `assets/hero.jpg`, de onde o `README.md`
a lê por URL absoluta, pois o PyPI não resolve caminhos relativos) e aparece na landing
`docs/index.md`. O logo e o favicon do cabeçalho (`theme.logo` / `theme.favicon` no `mkdocs.yml`)
são o recorte quadrado `docs/assets/favicon.png`. Para trocar a imagem:

1. Substitua `assets/hero.jpg` e `docs/assets/hero.jpg` pelo mesmo arquivo (JPEG, até 1600 px de
   largura) e crie um novo recorte quadrado em `docs/assets/favicon.png`. Mantenha o crédito da
   imagem no `README.md` e no `docs/index.md`.
2. Ajuste **tamanho e borda** direto nos atributos do `<img>` — `width="600"` (escala) e
   `style="border-radius: 15px;"` (borda arredondada, só no `docs/index.md`: GitHub e PyPI removem
   `style`) — e `width` também no `README.md`.
3. Defina a cor do cabeçalho em `docs/stylesheets/brand.css` (`--md-primary-fg-color`, mais a
   variante `slate` para o modo escuro) para combinar com o seu logo.

## Proteção do repositório & segurança (uma vez, com script)

`poe init` roda três helpers com gate de admin. Eles são **idempotentes e não bloqueantes**: sem
`gh`, sem auth, sem um remote do GitHub, ou sem direitos de admin do repositório, eles avisam e
pulam, então o `init` ainda completa para contribuidores e scaffolds offline. Rode qualquer um
deles isoladamente depois:

| Tarefa | O que provisiona |
|--------|--------------------|
| `poe enable_pages` | Fonte do GitHub Pages (branch gh-pages para docs versionada, senão Actions) |
| `poe enable_repo_rules` | O ruleset de branch `pr-quality-gate` + as configurações de merge que o PR gate precisa |
| `poe enable_security` | Relato privado de vulnerabilidades, alertas do Dependabot, atualizações de segurança do Dependabot |

### O ruleset `pr-quality-gate`

Aplicado a `~DEFAULT_BRANCH` (essa ref sobrevive a um rename de branch), buscado **pelo nome** para
que um novo run atualize no lugar em vez de criar uma duplicata:

| Regra | Configuração | Porquê |
|------|---------|-----|
| `pull_request` | `required_approving_review_count: 0` | ⚠️ **Precisa ser 0.** O GitHub proíbe aprovar o próprio PR, então qualquer valor ≥ 1 tranca um mantenedor solo para fora do merge do próprio trabalho. Zero ainda força toda mudança por um PR — essa é a real guarda. |
| `pull_request` | `required_review_thread_resolution: true` | Torna os comentários de review **vinculantes**: uma thread não resolvida bloqueia o merge em vez de ser decorativa. |
| `code_scanning` | CodeQL, security `high_or_higher`, alerts `errors` | Alertas ficam em `errors`: `errors_and_warnings`/`all` começam a bloquear merges em queries estilísticas, duplicando ruff/mypy com ruído. |
| `copilot_code_review` | `review_on_push: true` | É o **próprio tipo de regra** — não um parâmetro de `pull_request` (isso retorna HTTP 422 e faz o recurso parecer só de UI). |
| `non_fast_forward`, `deletion` | ligados | Sem force-push, sem deleção de branch no branch padrão. |
| `required_status_checks` | **vazio por padrão** | ⚠️ Deliberado. Um check obrigatório cujo nome nunca reporta bloqueia **todo** PR para sempre. Preencha `REQUIRED_CHECKS` em `bin/enable_repo_rules.sh` a partir de um PR real — `gh api repos/:owner/:repo/commits/<sha>/check-runs --jq ".check_runs[].name"` — depois rode de novo. |

**Deliberadamente não habilitado:** *Require code quality results* (severidade subjetiva de IA no
caminho de merge — ruff, mypy e os gates `bin/check_*.py` já impõem qualidade deterministicamente) e
*Restrict code coverage* (preview; o piso é fonte única no `.coveragerc` `fail_under`).

### Automático vs manual — a fronteira é config do repo vs plano da conta

**Nada aqui precisa de um clique.** Toda configuração de *repositório* acima é script. O que **não**
é script é o direito da sua *conta*: a regra `copilot_code_review` só dispara se o autor tem acesso
ao Copilot code review, e **code review não faz parte do Copilot Free**. Sem um plano qualificado, a
regra fica corretamente configurada e **inerte** — nenhum review aparece e nada dá erro. Esse
silêncio é a armadilha, porque o JSON do ruleset parece perfeito de qualquer jeito.

Toda outra regra (PR obrigatório, CI verde, CodeQL limpo) funciona independentemente de qualquer
plano do Copilot, então o ruleset vale a pena ser aplicado incondicionalmente. O Copilot Pro é
gratuito para estudantes, professores e mantenedores de OSS populares verificados.

> **Não** diagnostique isso com `gh api user/copilot_billing` → 404: esse endpoint é para
> gerenciamento de assentos de org/enterprise e dá 404 para uma conta pessoal mesmo com o Copilot
> Free ativo.

### Segurança

`SECURITY.md` na raiz do repositório é autodetectado pelo GitHub (sem chamada de API) e vira a
*Security policy* para Enabled; `poe enable_security` liga a entrada correspondente de relato
privado, mais os alertas do Dependabot e as atualizações de segurança. Bumps de versão comuns são
separados — veja `.github/dependabot.yml`, que usa `versioning-strategy: lockfile-only` para
atualizar o `poetry.lock` (mantendo a CI honesta sobre o que os consumidores instalam) sem nunca
reescrever suas faixas do `pyproject`.

> **A chave do cache do venv precisa hashear o `poetry.lock`.** Essa honestidade não é automática:
> um PR de bump `lockfile-only` produz, por construção, um diff que **só** toca o lockfile. Se a
> chave do cache hasheasse apenas o `pyproject.toml` (o defeito de #169), todo bump seria um *cache
> hit*, restauraria um `.venv` pré-bump, **pularia a instalação** e ficaria verde testando
> exatamente o conjunto de dependências que o PR se propunha a mudar. Como a classe `deps`
> entra no auto-merge tendo "a suíte de testes" como gate, isso mergeia bumps sem que nada os
> tenha exercitado. Os três workflows hasheiam `poetry.lock` **e** `pyproject.toml`, cacheiam
> só `.venv` (nunca um arquivo versionado) e rodam `poetry check --lock` como step próprio e
> incondicional, antes do restore do cache.

## Fluxo automatizado de PR (o quality gate)

Todo PR é classificado por `bin/pr_gate.py` (workflow `pr-gate.yaml`), que o rotula, posta um único
comentário fixo com uma tabela de status por eixo, e entrega as **classes seguras** ao auto-merge
nativo do GitHub. Duas regras são todo o design:

**Classificado por CAMINHO, nunca por tamanho do diff.** A mudança perigosa é *semântica*, não
grande: uma edição de um caractere em uma constante de schema/contrato é o menor diff possível e o
mais perigoso — e todo teste ainda passa, porque os testes afirmam o contrato que foi escrito.
Então o tamanho nunca decide elegibilidade; os caminhos alterados decidem. (O único lugar onde o
tamanho ainda importa — um diff `XL` é vetado — é **dispensado para um diff só de lockfile**, cuja
contagem de linhas acompanha quantos hashes de dependência mudaram, não o risco.)

| Classe de risco | Caminhos | Auto-merge? |
|------------|-------|-------------|
| `src` | `src/` | ❌ define o que "passar" significa |
| `tests` | `tests/` | ❌ define o que "passar" significa |
| `other` | qualquer coisa não casada | ❌ desconhecido = inseguro (default-deny) |
| `ci` | `.github/`, `bin/`, `.pre-commit-config.yaml` | ❌ (merge pelo fluxo normal) |
| `deps` | `pyproject.toml`, `poetry.lock`, `requirements.txt` | ✅ (a suíte de testes é o gate) |
| `docs` | `docs/`, `mkdocs.yml`, `README.md`, `CHANGELOG.md`, … | ❌ (merge pelo fluxo normal) |

**O consentimento é opt-OUT.** As classes seguras dão auto-merge **sem label**; adicione
`do-not-merge` para forçar um merge humano. O auto-merge nativo **não pula nada** — o GitHub segura
o merge até que todo check obrigatório do ruleset esteja verde, então o gate só decide
*elegibilidade*, nunca *se passou*.

Edite a tabela de risco (a constante `RISK_PATHS`) em `bin/pr_gate.py` para o layout real do seu
projeto.

### ⚠️ Depois de mudar a política do gate, faça o backfill dos PRs abertos

O gate roda em eventos de `pull_request`, então um PR que já estava **aberto** quando você muda a
política (as regras de classificação/consentimento em `pr_gate.py`, ou `allow_auto_merge` /
`delete_branch_on_merge`) **nunca é reavaliado** — ele mantém os labels e o estado de auto-merge que
recebeu sob as regras antigas até algum evento novo tocá-lo. Isso não é um bug; o gate simplesmente
nunca rodou de novo. Então, depois de mergear uma mudança de política, rode o backfill:

```bash
gh workflow run pr-gate.yaml -f backfill=true   # reavalia todo PR aberto
# para um PR do Dependabot, `gh pr comment <n> --body "@dependabot rebase"` também funciona
```

### PRs mergeados por bot e o reconciler

Um PR mergeado por **auto-merge nativo** (uma ação de bot) **não** fecha a issue vinculada e **não**
deleta o branch, mesmo com `delete_branch_on_merge` ligado — ações feitas por bot são
deliberadamente inertes para prevenir recursão de automação. O `pr-reconcile.yml` conserta ambos:
fecha as issues do `Closes #N` e deleta o branch de head dos PRs mergeados. Seu **run diário
agendado é o conserto real** — eventos agendados são isentos da supressão de "sem novos runs de
workflow" que também engole o caminho rápido `pull_request: [closed]` de um merge de bot. A latência
é de até um dia; esse é o custo aceito de não precisar de um personal access token.

### PRs fechados sem merge

O `delete_branch_on_merge` nunca dispara para um PR **fechado sem merge**, então o branch ficaria
acumulado no `origin`. O `delete-closed-pr-branch.yml` (que chama
`bin/delete_closed_pr_branch.sh`) apaga o branch de head de um PR do mesmo repositório fechado sem
merge, só quando todas as proteções valem: o PR não vem de um fork, o branch é de vida curta no
formato `<type>/<N>-<slug>`, não é o branch padrão nem a base de outro PR aberto, não é protegido,
e sua ponta ainda é a head do PR. Um branch pulado é nomeado, com o motivo, no resumo do job.
Nada se perde: o resumo registra a ref e o sha, e a página do PR oferece **Restore branch**.
O GitHub não roda workflows de `pull_request` enquanto o PR tem conflito de merge; nesse caso
apague o branch à mão.

### O gate de work-ledger

`bin/check_backlog_ledger.py` (pre-commit + CI) reprova um branch que toca `src/` ou caminhos de CI
mas não adiciona um ledger `docs/backlog/<kebab>_YYYYMMDD_HHMMSS.md` com um checklist `- [ ]` —
tornando a convenção de work-ledger por branch estrutural, em vez de algo que você lembra. Branches
rotineiros só de docs/deps/tests não precisam de nenhum.
