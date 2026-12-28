"""Unit tests for ``bin/check_required_checks_sync.py`` in its plain-list mode."""

import argparse
import importlib.util
from pathlib import Path
import re
from types import ModuleType

import pytest


_PATH_BIN = Path(__file__).resolve().parents[2] / "bin"
_STR_CHECK = "Review threads answered"
_STR_POST = f"gh api repos/o/r/check-runs -X POST -f name='{_STR_CHECK}'"
_STR_ON_EVERY_PR = "pull_request_target: {types: [opened, reopened, synchronize]}"
_DICT_PR = {"github.event_name": "pull_request"}


def _load() -> ModuleType:
    """Load the gate by path (``bin/`` is not a package).

    Returns
    -------
    ModuleType
        The imported module.
    """
    cls_spec = importlib.util.spec_from_file_location(
        "check_required_checks_sync", _PATH_BIN / "check_required_checks_sync.py"
    )
    cls_module = importlib.util.module_from_spec(cls_spec)
    cls_spec.loader.exec_module(cls_module)
    return cls_module


cls_gate = _load()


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
        f'    if: "{str_if}"\n    steps:\n      - run: |\n          {_STR_POST}\n',
        encoding="utf-8",
    )


@pytest.mark.parametrize("obj_if", [True, "true", "${{ true }}", "false || true"])
def test_a_literal_true_condition_always_runs(obj_if: object) -> None:
    """A job that says ``if: true`` is not conditional."""
    assert cls_gate.eval_job_if(obj_if, dict_context=_DICT_PR) is True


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
    assert cls_gate.eval_job_if(obj_if, dict_context=_DICT_PR) is not True


@pytest.mark.parametrize(
    ("str_on", "str_if"),
    [
        (_STR_ON_EVERY_PR, "always()"),
        (
            _STR_ON_EVERY_PR,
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

    assert cls_gate.check_run_producers({_STR_CHECK}, path_workflows=tmp_path) == []


@pytest.mark.parametrize(
    ("str_on", "str_if"),
    [
        ("pull_request_target: {types: [closed]}", "always()"),
        ("pull_request: {paths: [src/**]}", "always()"),
        (_STR_ON_EVERY_PR, "startsWith(github.event_name, 'pull_request_review')"),
        (_STR_ON_EVERY_PR, "github.event_name == 'issue_comment' && (x || y)"),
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

    assert len(cls_gate.check_run_producers({_STR_CHECK}, path_workflows=tmp_path)) == 1


@pytest.mark.parametrize(
    ("str_if", "int_findings"), [("false", 1), ("failure()", 1), ("always()", 0), ("x.y", 0)]
)
def test_the_condition_of_the_posting_step_counts(
    tmp_path: Path, *, str_if: str, int_findings: int
) -> None:
    """A step known not to run posts nothing; an unknown condition is no evidence."""
    (tmp_path / "poster.yml").write_text(
        f"name: poster\non: {{{_STR_ON_EVERY_PR}}}\njobs:\n  post:\n    steps:\n"
        f"      - if: {str_if}\n        run: |\n          {_STR_POST}\n",
        encoding="utf-8",
    )

    assert len(cls_gate.check_run_producers({_STR_CHECK}, path_workflows=tmp_path)) == int_findings


def test_each_job_is_evaluated_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """A job that many others need does not multiply the work."""
    list_calls = []
    fn_eval = cls_gate.eval_job_if
    monkeypatch.setattr(
        cls_gate,
        "eval_job_if",
        lambda *tuple_args, **dict_kwargs: (
            list_calls.append(tuple_args) or fn_eval(*tuple_args, **dict_kwargs)
        ),
    )
    dict_jobs = {
        str(int_job): {"needs": [str(int_need) for int_need in range(int_job)]}
        for int_job in range(12)
    }

    cls_gate.job_states(dict_jobs, dict_context=_DICT_PR)

    assert len(list_calls) == len(dict_jobs)


def test_jobs_that_need_each_other_are_unknown() -> None:
    """GitHub refuses such a workflow; the gate must not recurse without end."""
    dict_jobs = {"a": {"needs": "b"}, "b": {"needs": "a"}}

    assert cls_gate.job_states(dict_jobs, dict_context=_DICT_PR) == {"a": None, "b": None}


def test_a_poster_that_needs_an_unreachable_job_is_refused(tmp_path: Path) -> None:
    """A job is skipped when the job it needs is."""
    (tmp_path / "poster.yml").write_text(
        f"name: poster\non: {{{_STR_ON_EVERY_PR}}}\njobs:\n"
        "  first:\n    if: false\n    steps: []\n"
        f"  post:\n    needs: first\n    steps:\n      - run: |\n          {_STR_POST}\n",
        encoding="utf-8",
    )

    assert len(cls_gate.check_run_producers({_STR_CHECK}, path_workflows=tmp_path)) == 1


def _pr_jobs(path_dir: Path, *, str_jobs: str) -> tuple:
    """Return what the gate reads from one workflow that every PR starts.

    Parameters
    ----------
    path_dir : pathlib.Path
        The workflows directory.
    str_jobs : str
        The content of ``jobs:``, in flow style.

    Returns
    -------
    tuple
        The check names, each with whether every PR gets it, and the problems.
    """
    (path_dir / "ci.yml").write_text(f"on: pull_request\njobs: {str_jobs}\n", encoding="utf-8")
    return cls_gate.pr_jobs(path_dir)


@pytest.mark.parametrize(
    ("str_if", "bool_runs"),
    [
        ("always()", True),
        ("!cancelled()", True),
        ("failure()", False),
        ("success()", False),
        ("true", False),
    ],
)
def test_a_skipped_dependency_skips_the_job_unless_a_status_function_says_otherwise(
    tmp_path: Path, *, str_if: str, bool_runs: bool
) -> None:
    """GitHub adds an implicit ``success()`` only when the condition calls no status function."""
    str_jobs = f"{{first: {{if: false}}, last: {{needs: first, if: '{str_if}'}}}}"

    assert _pr_jobs(tmp_path, str_jobs=str_jobs)[0]["last"] is bool_runs


def test_a_backslash_in_a_matrix_value_stays_in_the_check_name(tmp_path: Path) -> None:
    """The value is text, not a replacement template."""
    str_jobs = (
        "{t: {name: 'run ${{ matrix.path }}', strategy: {matrix: {path: ['C:\\python\\tools']}}}}"
    )

    assert list(_pr_jobs(tmp_path, str_jobs=str_jobs)[0]) == ["run C:\\python\\tools"]


def test_a_matrix_job_without_a_name_gets_its_values_in_parentheses(tmp_path: Path) -> None:
    """GitHub appends the values of the combination to the job id."""
    str_jobs = "{t: {strategy: {matrix: {os: [a, b], fast: [true]}}}}"

    assert list(_pr_jobs(tmp_path, str_jobs=str_jobs)[0]) == ["t (a, true)", "t (b, true)"]


@pytest.fixture
def path_reusable(tmp_path: Path) -> Path:
    """Return a workflows directory where one workflow calls another beside its own job.

    Returns
    -------
    pathlib.Path
        The directory; the workflow also emits ``lint``.
    """
    _pr_jobs(tmp_path, str_jobs="{call: {uses: ./x.yml}, lint: {steps: []}}")
    return tmp_path


@pytest.mark.parametrize(("str_required", "int_status"), [("lint", 0), ("call / inner", 1)])
def test_a_reusable_workflow_fails_only_a_name_it_could_emit(
    path_reusable: Path, *, str_required: str, int_status: int
) -> None:
    """An unrelated call does not block the gate; a required name nobody emits still does."""
    path_list = path_reusable / "required.txt"
    path_list.write_text(f"{str_required}\n", encoding="utf-8")
    cls_args = argparse.Namespace(required_list=str(path_list), workflows=str(path_reusable))

    assert cls_gate.check_required_list(cls_args) == int_status


def test_the_provisioned_ruleset_requires_only_checked_names() -> None:
    """``enable_repo_rules.sh`` requires no workflow check that this gate does not compare.

    ``CodeQL`` is the exception: GitHub's code scanning posts it, so no workflow file names it.
    """
    str_script = (_PATH_BIN / "enable_repo_rules.sh").read_text(encoding="utf-8")
    str_array = re.search(r"^REQUIRED_CHECKS=\(\n(.*?)^\)", str_script, re.M | re.S).group(1)
    set_provisioned = set(re.findall(r'^\s*"([^"]+)"', str_array, re.M))
    set_listed = set((_PATH_BIN / "required-checks.txt").read_text(encoding="utf-8").splitlines())

    assert set_provisioned - set_listed == {"CodeQL"}
