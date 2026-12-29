# `.github/` — CI and recurrent automation

Guidance for agents and contributors working in this project's `.github/`.

## What ships by default

The scaffold ships **event-driven** CI only — workflows triggered by `push` and
`pull_request`. Three run on a clock: `contract-drift.yaml`, `docstring-urls.yml` and
`pr-reconcile.yml`. Keep that list short: a scheduled
job runs whether or not anyone needs it, costs runner minutes, and can fail
silently long after the person who added it has moved on.

**Add a time-triggered job only when the project genuinely needs one, and write
down *why* in the workflow file.**

## Recurrent (scheduled) workflows

To run a workflow on a schedule, add an `on.schedule` trigger with a cron
expression:

```yaml
on:
  schedule:
    - cron: '0 3 * * 1'   # 03:00 UTC every Monday
  workflow_dispatch: {}    # also allow a manual run from the Actions tab
```

Gotchas that bite people:

- **Cron is UTC**, always — not your local timezone. Convert deliberately.
- **Minimum granularity is 5 minutes**; anything finer is rejected.
- **Runs can be delayed** (sometimes by many minutes) when GitHub's runner pool
  is busy — never rely on exact timing.
- **Scheduled workflows auto-disable after ~60 days of repository inactivity**
  (no pushes). They resume only when someone pushes or re-enables them.
- Always pair `schedule` with `workflow_dispatch` so you can trigger a run
  on demand without waiting for the next tick.

Common legitimate uses: nightly end-to-end tests, a scheduled CodeQL / security
scan, a stale-issue/PR bot, cache warming, scheduled data refresh.

## Dependency updates (Dependabot)

Dependabot version updates are a worked example of "recurrent automation". They
live in `.github/dependabot.yml`, and the `schedule.interval` key is
**mandatory** — there is no manual-only cadence. Pick one:

- `daily` — fast-moving app with active maintainers watching the PR queue.
- `weekly` — the typical default.
- `monthly` — low-churn project or a stable library.

```yaml
version: 2
updates:
  - package-ecosystem: "npm"          # "pip" for Python projects; also "docker", "gomod", …
    directory: "/"
    schedule:
      interval: "weekly"              # daily | weekly | monthly — choose per project
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
```

### Want updates with no cadence?

Enable **Dependabot security updates** instead — they are *event-driven* (a PR
opens only when a CVE advisory matches a dependency), need **no**
`dependabot.yml`, and run on no schedule at all. Turn them on in
*Settings → Code security → Dependabot*, or via the API:

```bash
gh api -X PUT repos/{owner}/{repo}/vulnerability-alerts
gh api -X PUT repos/{owner}/{repo}/automated-security-fixes
```

## Publishing packages — prefer OIDC / trusted publishing over stored tokens

When a release workflow publishes a package to a registry, default to the registry's **OIDC /
trusted-publishing** flow — **never** a stored long-lived API token committed as a secret. The
principle is registry-agnostic; only the concrete action differs:

| Ecosystem | OIDC / trusted publishing |
|-----------|---------------------------|
| Python (PyPI / Test PyPI) | `pypa/gh-action-pypi-publish@release/v1`, no `password:` |
| npm | trusted publishing (2025) + `--provenance` |
| Rust (crates.io), RubyGems | trusted publishing (OIDC) |
| Go | no token at all — publishing is a signed VCS tag |

Rules:

- Set `permissions: id-token: write` on the publish job and bind it to a **GitHub Environment**
  (per-index, self-documenting: `release_pypi`, `release_test_pypi`, `release_npm`, …).
- **Never commit a long-lived token.** Fall back to a short-lived scoped token **only** where the
  registry/CI lacks OIDC (trade-off: OIDC works only from CI — keep a token if you must publish
  from a laptop).
- The trusted publisher's claims (owner, repo, **exact workflow filename**, environment) and its
  registered project name must match the running workflow, or the upload fails with an opaque
  `invalid-publisher`. Register a *pending publisher* before the first release.

Why: no long-lived secret to store, leak, or rotate; the upload token is short-lived and bound to
this repo/workflow/environment. This is each registry's own recommended path.

## Gate parity — every gate in BOTH pre-commit and CI

CI runs its gates as **explicit steps** in `tests.yaml`, not via `pre-commit run`, so adding a
hook to `.pre-commit-config.yaml` does **not** cover CI. Every lint/static/test gate must be
wired into **both** files, in the same change — otherwise a `--no-verify` commit or an
uninstalled hook slips straight past branch-protection CI (which runs the workflow, not local
hooks). The gates that must stay mirrored:

| Gate | CI job |
|------|--------|
| `ruff check`, `ruff format --check`, `mypy`, filename check, `actionlint` | `lint` |
| `codespell`, `pydocstyle`, the `check_docstrings` / `check_typing` / `check_provenance` / `check_dtypes` / `check_docs_sections` / `check_backlog_ledger` scripts, shell/sql/yaml lints, coverage floor | `test`, Linux legs |
| unit + integration tests | `test`, every leg |

Local only: hooks with nothing to check here (`hadolint`), the commit-message hooks, the generic
`pre-commit-hooks` file checks, and `check-urls`, which depends on third-party sites.

- **Single-source the coverage floor.** `.coveragerc` `[report] fail_under` is the one value;
  pre-commit's `coverage-check` and the CI `Run Coverage Gate` both read it — never duplicate a
  `--cov-fail-under=NN` literal. The CI coverage gate runs on **every** PR (the badge step is
  main/tags-only, so without it a PR could drop below the floor uncaught).
- **Version-floor consistency.** `requires-python`, `ruff target-version`, `mypy.ini
  python_version`, and the CI `python-version` matrix must all agree. Pin mypy's `python_version`
  to the **floor** (not the newest) so a too-new construct fails locally, not only on the CI
  floor leg. Derive the matrix from `requires-python` — no leg below the floor.

## Workflow lint — `actionlint`, not `yamllint`

`yamllint` checks that a workflow is well-formed YAML. `actionlint` checks that GitHub will run
it: a valid webhook event that is not a workflow trigger makes GitHub reject the whole file, so
nothing runs and no hook is red. `bin/lint_actions.sh` runs it and pins shellcheck to
`--severity=warning`, the same level as `bin/*.sh`. It skips when `actionlint` is absent, except
in CI, where `LINT_ACTIONS_REQUIRED=1` makes that a failure.

## `.coderabbit.yaml`

It sets how the bot reviews; the conventions themselves stay in the `AGENTS.md` files it points
to. After editing it, validate against the
[schema](https://storage.googleapis.com/coderabbit_public_assets/schema.v2.json): a key in the
wrong place is ignored silently.

## Validating CI locally with `act`

`act` runs the workflow in a local Docker container — a fast loop for the legs it can run,
complementary to (not a replacement for) pushing so the full matrix runs on GitHub's runners.

- It only runs **Linux** — narrow every invocation with `--matrix os:ubuntu-latest`; let
  GitHub cover the `macos`/`windows` legs.
- Validate the **risky single leg**, not the whole matrix — e.g. a newest-Python leg where a dep
  may lack wheels: `act --matrix os:ubuntu-latest --matrix python-version:3.14 -j test`.
- **Docker Desktop on Linux** puts its socket at `~/.docker/desktop/docker.sock` — export
  `DOCKER_HOST=unix://$HOME/.docker/desktop/docker.sock` or `act` reports the daemon is down.

## Blocked work

An issue labelled `state:blocked` carries a `**Blocked by:**` line (enforced by the issue
template guard) naming each blocker:

- `repo#N` — the specific upstream issue. Link blueprintx#601 only when the blocker really is
  BlueprintX 1.0, never as a generic stand-in.
- `decision: …` — the blocker is a choice nobody has made yet. A `decision:` blocker is never
  auto-cleared; only the owner's answer lifts it.

"Blocked" with no named blocker is not a status, it is a question the board cannot answer.

The native `blocked_by` relationship works within one repository only, so a cross-repo blocker
lives on this line. Mirror same-repo blockers natively too, and fill the board's "Blocked by"
field.
