# AGENTS.md

Guidance for agents working in this repository.

## Engineering principles

Read `PRINCIPLES.md` for the single-responsibility and function-design rules this project follows.

## Shared conventions

The boundary rules, data-handling guardrails, runtime type-checking notes and naming conventions
live in `.claude/CLAUDE.md`. Only Claude Code loads that file on its own: read it before editing
code. A caller imports a seam package-qualified, as in
`from opendata_b3._internal.utils.http_downloader import download_file`.

## What this package is

Typed readers of B3's public datasets, published on PyPI as `opendata-b3`.

## Layout

```
src/opendata_b3/
    __init__.py            # exports only __version__
    config.py              # public types of the reader parameters
    daily_bulletin/  market_data/  market_files/     # one folder per macro-section,
    platforms/  search_trading_session/  warranties/ # each the public import path
    _internal/             # PRIVATE — ships in the wheel, but not a public API
        utils/             # vendored helpers (dtypes, tabular_reader, retry, http_downloader,
                           #   text, zip_extractor, br_identifiers, typing/, ...)
        config/            # ALL private structural declarations (one config/AGENTS.md maps them)
            contracts/     # FileContract declarations (one per input source)
            ports/         # private behavioural ABCs (IngestionReader)
tests/
    unit/  integration/  fixtures/
```

**Public vs private.** Consumers import `opendata_b3` (your core). Everything under
`opendata_b3._internal` is vendored support code: it ships inside the wheel (so imports
resolve after `pip install`), but the leading underscore marks it off-limits — keep it out
of your public `__all__`. The internal imports are package-qualified
(`from opendata_b3._internal.utils.dtypes import …`).

## Architecture

- **One public class per module/file.** The public class is named after the file
  (`user_service.py` → `UserService`). When helpers share no state and need no lifecycle,
  prefer **module-level functions** over a utility class. A private/shared base class gets
  its **own** `_`-prefixed file (`_base_reader.py`) — never share a module with a public
  class.
- **Separate I/O from logic**: pure functions in the core, side effects at the edges.
- Reach for a class only when there is **state + lifecycle**, **interface conformance**, or
  **dependency injection** — otherwise a module of functions is the right shape.
- **No redundant package-name subfolder.** When the package's whole purpose is one domain
  (e.g. `calendars`), do **not** nest a subfolder that repeats the package name
  (`src/opendata_b3/opendata_b3-ish/`) — the package name already conveys the scope. Keep
  public modules **flat** at `src/opendata_b3/` (`src/opendata_b3/calendar_br.py`), and put
  non-exported abstract bases / internals under `_internal/`.
- **On migration, reuse the target's own implementation.** When lifting code in from another
  repo, if this project already has an equivalent module (its own `_internal` typing engine, a
  helper), rewrite the imports to **this** project's version and discard the source's duplicate —
  never vendor a second copy (DRY). The scaffold's own `rewrite_internal_imports` embodies this.

## Conventions (inherited from `templates/python-common/`)

- **Ruff**: linter + formatter. Line-length 99, 4-space indent, double quotes, NumPy docstrings.
- **Pre-commit**: ruff, pydocstyle, codespell, commitizen, gitlint, unit + integration
  tests, coverage badge.
- **Tests**: `pytest` — `bash bin/poe_exec.sh unit_tests` (`poetry run pytest tests/unit/`). Write
  pytest-style functions with fixtures, not `unittest.TestCase`.
- **Explicit column typing & Brazilian identifiers** — if the library touches pandas, type
  every DataFrame on load via `apply_dtypes` (`_internal.utils.dtypes`, never pandas'
  inference), route reads through `_internal.utils.tabular_reader`, and use
  `_internal.utils.br_identifiers` for CNPJ/CPF (alphanumeric-aware for the 2026 CNPJ).
- **No `.env`** — a distributable library has no runtime env to seed (unlike the service
  tiers), so none is shipped.
- **Logging via dependency injection** — never hard-import a logging backend in a helper;
  inject a logger (stdlib default), as `LogEmitter` in `_internal/utils/retry/` shows; see
  `_internal/utils/AGENTS.md`.
- **Every imported package is a direct dependency.** If a module `import`s a package, declare
  it in `pyproject.toml` — even when it is already installed transitively via another dep. A
  transitive presence is an accident of another package's tree and breaks silently the day that
  package drops or version-caps it. Run `poetry add <pkg>` for anything you import.

## Releasing to PyPI

Two workflows ship under `.github/workflows/` (present only when a GitHub remote is set up):

- `release-test-pypi.yaml` — publish to **Test PyPI** first (`workflow_dispatch`).
- `release-pypi.yaml` — publish to **PyPI**, cut a GitHub release, then deploy the **versioned
  docs** with `mike deploy --update-aliases <X.Y> latest` (skipped for prereleases, so a suffixed
  version never moves `latest`).

**Docs are versioned via [mike](https://github.com/jimporter/mike)** and served from the
`gh-pages` branch — `docs.yaml` is a strict *build check only* and never deploys. Pages must be
set to "Deploy from a branch → gh-pages" via `poe enable_pages`, which waits until the first
release creates that branch. See `docs/contributing.md`.

Both gate on the version being greater than what is already published, build with
`python -m build`, and publish through OIDC trusted publishing (no token secrets), each in the
GitHub Environment named after its workflow (`release-pypi`, `release-test-pypi`).

## Extending this package

- Keep `src/opendata_b3/` as the importable package root; a reader goes in its macro-section.
- Mirror the test folder hierarchy to match the package structure.

## Project memory — thin root, lazy leaves

Guidance lives in `AGENTS.md`. Each one has a sibling `CLAUDE.md` that only imports it, because
Claude Code reads `CLAUDE.md`; `bin/check_agents_md_pairs.sh` enforces the pair. Edit `AGENTS.md`.

This root file is a **thin index**: keep it scannable (what the project is, its structure, the few
commands that matter, the non-negotiable rules) and push domain detail into **leaf** files
(`bin/`, `docs/`, `.github/`, `_internal/*/`). Claude Code loads a leaf **lazily**, on directory
entry; other agents should read the leaf of the directory they edit.

**Never** import a leaf from the root with `@path`. It is an **eager import**: Claude Code inlines
the file at session start, so every leaf would load in every session. The one allowed `@` import is
a `CLAUDE.md` importing the `AGENTS.md` beside it.

Corollary: a prose rule here cannot guard what `settings.json` / hooks auto-approve — put hard
guardrails in permissions or hooks, and keep these files for what config cannot express.
