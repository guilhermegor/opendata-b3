#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib/common.sh"

cd "$SCRIPT_DIR/.."

POETRY="bash $SCRIPT_DIR/poetry_exec.sh"

print_status info "ruff check --fix"
$POETRY run ruff check --fix .

print_status info "ruff format"
$POETRY run ruff format .

print_status info "mypy (from src/)"
(cd src && bash "$SCRIPT_DIR/poetry_exec.sh" run mypy --config-file ../mypy.ini .)

print_status info "codespell"
$POETRY run codespell .

print_status info "pydocstyle"
$POETRY run pydocstyle .

print_status info "docstring/signature agreement"
$POETRY run python bin/check_docstrings.py

print_status info "runtime type-checker application"
$POETRY run python bin/check_typing.py

print_status info "numeric dtype policy"
$POETRY run python bin/check_dtypes.py

print_status info "ingestion provenance stamp"
$POETRY run python bin/check_provenance.py

print_status info "docs skeleton (slug + nav)"
$POETRY run python bin/check_docs_sections.py

print_status info "cyclomatic complexity"
bash bin/check_complexity.sh

print_status info "function length"
$POETRY run python bin/check_function_length.py

print_status info "one assert"
$POETRY run python bin/check_one_assert.py

print_status info "layer imports"
$POETRY run python bin/check_layer_imports.py

print_status info "dead code"
$POETRY run python bin/check_dead_code.py --require-vulture

print_status info "all exports"
$POETRY run python bin/check_all_exports.py

print_status info "comment budget"
$POETRY run python bin/check_comment_budget.py --require-baseline

print_status info "README structure"
bash bin/check_readme_structure.sh --require-footer README.md

print_status info "AGENTS.md pairs"
bash bin/check_agents_md_pairs.sh --root .

print_status info "dependencies"
bash bin/lint_deps.sh

print_status info "unreachable modules"
$POETRY run python bin/check_unreachable_modules.py

print_status info "docs language"
$POETRY run python bin/check_docs_language.py

print_status info "description sync"
$POETRY run bash bin/check_description_sync.sh

print_status info "subprocess encoding"
$POETRY run python bin/check_subprocess_encoding.py

print_status info "identifier masking"
$POETRY run python bin/check_identifier_masking.py

print_status info "fixture scope"
$POETRY run python bin/check_fixture_scope.py

print_status info "docs code references"
$POETRY run python bin/check_docs_code_refs.py

print_status info "logo sync"
bash bin/check_logo_sync.sh

print_status info "secret scan"
bash bin/check_secrets.sh

print_status info "unix filename validity"
bash bin/check_unix_filenames.sh

print_status info "shell"
bash bin/lint_shell.sh

print_status info "sql"
bash bin/lint_sql.sh

print_status info "yaml"
bash bin/lint_yaml.sh

print_status info "github actions"
bash bin/lint_actions.sh

print_status info "docs drift"
$POETRY run python bin/check_docs_drift.py

print_status info "docs gap"
$POETRY run python bin/check_docs_gap.py --root .

print_status info "dynamic version stub"
$POETRY run python bin/check_dynamic_version_stub.py

print_status info "template residue"
$POETRY run python bin/check_template_residue.py

print_status info ".specs structure"
bash bin/check_specs_structure.sh --root .

print_status info "required checks"
$POETRY run python bin/check_required_checks_sync.py --required-list bin/required-checks.txt

print_status success "lint OK — every gate passed"
