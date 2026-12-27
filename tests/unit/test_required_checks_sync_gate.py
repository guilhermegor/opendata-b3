"""Unit tests for ``bin/check_required_checks_sync.py`` in its plain-list mode."""

import importlib.util
from pathlib import Path
import re
from types import ModuleType

import pytest


_BIN = Path(__file__).resolve().parents[2] / "bin"
_CHECK = "Review threads answered"
_POST = f"gh api repos/o/r/check-runs -X POST -f name='{_CHECK}'"
_ON_EVERY_PR = "pull_request_target: {types: [opened, reopened, synchronize]}"


def _load() -> ModuleType:
    """Load the gate by path (``bin/`` is not a package).

    Returns
    -------
    ModuleType
        The imported module.
    """
    cls_spec = importlib.util.spec_from_file_location(
        "check_required_checks_sync", _BIN / "check_required_checks_sync.py"
    )
    cls_module = importlib.util.module_from_spec(cls_spec)
    cls_spec.loader.exec_module(cls_module)
    return cls_module


gate = _load()


def _write_workflow(path_dir: Path, *, str_name: str, str_on: str, str_if: str) -> None:
    """Write a workflow whose only job posts the check-run.

    Parameters
    ----------
    path_dir : pathlib.Path
        The workflows directory.
    str_name : str
        The workflow's name, and its file name.
    str_on : str
        One entry of ``on:``.
    str_if : str
        The job's ``if:``.
    """
    (path_dir / f"{str_name}.yml").write_text(
        f"name: {str_name}\non:\n  {str_on}\njobs:\n  post:\n    runs-on: ubuntu-latest\n"
        f'    if: "{str_if}"\n    steps:\n      - run: |\n          {_POST}\n',
        encoding="utf-8",
    )


@pytest.mark.parametrize("obj_if", [True, "true", "${{ true }}", "false || true"])
def test_a_literal_true_condition_always_runs(obj_if: object) -> None:
    """A job that says ``if: true`` is not conditional."""
    assert gate.if_always_true(obj_if)


@pytest.mark.parametrize(
    "obj_if",
    [
        False,
        "${{ false }}",
        "github.event.pull_request.draft == false",
        "github.event_name == 'push' && true",
    ],
)
def test_a_false_or_unknown_condition_does_not_always_run(obj_if: object) -> None:
    """Only a condition known to be true makes the job unconditional."""
    assert not gate.if_always_true(obj_if)


@pytest.mark.parametrize(
    ("str_on", "str_if"),
    [
        (_ON_EVERY_PR, "always()"),
        (
            _ON_EVERY_PR,
            "!startsWith(github.event_name, 'issue') && (github.event_name != 'push' || x)",
        ),
        ("workflow_run: {workflows: [gate]}", "always()"),
    ],
)
def test_a_producer_that_every_new_pr_reaches_is_accepted(
    tmp_path: Path, *, str_on: str, str_if: str
) -> None:
    """A direct trigger counts, and so does a relay of a workflow that every PR starts."""
    (tmp_path / "gate.yml").write_text(
        "name: gate\non: pull_request\njobs: {}\n", encoding="utf-8"
    )
    _write_workflow(tmp_path, str_name="poster", str_on=str_on, str_if=str_if)

    assert gate.check_run_producers({_CHECK}, path_workflows=tmp_path) == []


@pytest.mark.parametrize(
    ("str_on", "str_if"),
    [
        ("pull_request_target: {types: [closed]}", "always()"),
        ("pull_request: {paths: [src/**]}", "always()"),
        (_ON_EVERY_PR, "startsWith(github.event_name, 'pull_request_review')"),
        (_ON_EVERY_PR, "github.event_name == 'issue_comment' && (x || y)"),
        ("workflow_run: {workflows: [nightly]}", "always()"),
        ("workflow_run: {workflows: [gate], branches: [main]}", "always()"),
        ("workflow_run: {workflows: [gate], branches-ignore: [wip/**]}", "always()"),
        (
            "workflow_run: {workflows: [gate]}",
            "startsWith(github.event.workflow_run.event, 'pull_request_review')",
        ),
    ],
    ids=[
        "closed-only",
        "path-filter",
        "review-job",
        "comment-job",
        "other-relay",
        "branch-relay",
        "branch-ignore-relay",
        "review-relay",
    ],
)
def test_a_producer_that_a_new_pr_does_not_reach_is_refused(
    tmp_path: Path, *, str_on: str, str_if: str
) -> None:
    """The check would stay pending on a PR that nobody reviewed yet."""
    (tmp_path / "gate.yml").write_text(
        "name: gate\non: pull_request\njobs: {}\n", encoding="utf-8"
    )
    (tmp_path / "nightly.yml").write_text(
        "name: nightly\non: schedule\njobs: {}\n", encoding="utf-8"
    )
    _write_workflow(tmp_path, str_name="poster", str_on=str_on, str_if=str_if)

    assert len(gate.check_run_producers({_CHECK}, path_workflows=tmp_path)) == 1


def test_a_poster_that_needs_an_unreachable_job_is_refused(tmp_path: Path) -> None:
    """A job is skipped when the job it needs is."""
    (tmp_path / "poster.yml").write_text(
        f"name: poster\non: {{{_ON_EVERY_PR}}}\njobs:\n"
        "  first:\n    if: false\n    steps: []\n"
        f"  post:\n    needs: first\n    steps:\n      - run: |\n          {_POST}\n",
        encoding="utf-8",
    )

    assert len(gate.check_run_producers({_CHECK}, path_workflows=tmp_path)) == 1


def test_the_provisioned_ruleset_requires_only_checked_names() -> None:
    """``enable_repo_rules.sh`` requires no workflow check that this gate does not compare.

    ``CodeQL`` is the exception: GitHub's code scanning posts it, so no workflow file names it.
    """
    str_script = (_BIN / "enable_repo_rules.sh").read_text(encoding="utf-8")
    str_array = re.search(r"^REQUIRED_CHECKS=\(\n(.*?)^\)", str_script, re.M | re.S).group(1)
    set_provisioned = set(re.findall(r'^\s*"([^"]+)"', str_array, re.M))
    set_listed = set((_BIN / "required-checks.txt").read_text(encoding="utf-8").splitlines())

    assert set_provisioned - set_listed == {"CodeQL"}
