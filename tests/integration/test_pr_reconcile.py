"""Integration tests for ``bin/pr_reconcile.sh``, run against a stubbed ``gh`` and ``git``."""

from functools import partial
import os
from pathlib import Path
import shutil
import subprocess

import pytest


pytestmark = pytest.mark.skipif(os.name == "nt", reason="the script only runs on a Linux runner")

_GH_STUB = """#!/bin/bash
echo "gh $*" >>"$STUB_LOG"
[[ -n "${STUB_FAIL:-}" && "$*" == *"$STUB_FAIL"* ]] && exit 1
case "$*" in
*"issue view"*) echo OPEN ;;
*"--json state "*) echo "${STUB_STATE:-MERGED}" ;;
*"--json closingIssuesReferences"*) echo "o/r#65" ;;
*"--json isCrossRepository"*) echo "false aaa111 feat-x" ;;
*"matching-refs/heads/feat-x"*)
    echo "refs/heads/feat-x-2 ccc333"
    [[ -n "${STUB_LIVE_SHA-aaa111}" ]] && echo "refs/heads/feat-x ${STUB_LIVE_SHA-aaa111}"
    ;;
*"pr list"*) echo 7 ;;
esac
exit 0
"""
_GIT_STUB = """#!/bin/bash
echo "git $*" >>"$STUB_LOG"
[[ "${STUB_FAIL:-}" != "git $1" ]]
"""


def _write_stub(tuple_stub: tuple[str, str], *, path_dir: Path) -> None:
    """Write one executable stub command.

    Parameters
    ----------
    tuple_stub : tuple of (str, str)
        Command name and script body.
    path_dir : pathlib.Path
        Directory for the stub.
    """
    path_stub = path_dir / tuple_stub[0]
    path_stub.write_text(tuple_stub[1], encoding="utf-8")
    path_stub.chmod(0o755)


def _reconcile(path_tmp: Path, **dict_env: str) -> tuple[int, str]:
    """Run the script with stubbed commands and return its exit code and command log.

    Parameters
    ----------
    path_tmp : pathlib.Path
        Directory for the stubs and the log.
    **dict_env : str
        Extra environment variables.

    Returns
    -------
    tuple of (int, str)
        The exit code and every stubbed command that ran.
    """
    list_stubs = [("gh", _GH_STUB), ("git", _GIT_STUB)]
    list(map(partial(_write_stub, path_dir=path_tmp), list_stubs))
    path_log = path_tmp / "log"
    path_log.touch()
    path_script = Path(__file__).resolve().parents[2] / "bin" / "pr_reconcile.sh"
    # S603 is a false positive, since bash runs a script from this repository.
    cls_result = subprocess.run(  # noqa: S603
        [shutil.which("bash") or "bash", str(path_script)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env={
            **os.environ,
            "PATH": f"{path_tmp}{os.pathsep}{os.environ['PATH']}",
            "STUB_LOG": str(path_log),
            "GH_TOKEN": "t",
            "GH_REPO": "o/r",
            "EVENT_PR": "",
            **dict_env,
        },
    )
    return cls_result.returncode, path_log.read_text(encoding="utf-8")


@pytest.fixture
def arranged_reconcile_merged_pr_closes_linked_issue(tmp_path: Path) -> tuple:
    """Arrange this case: a merged PR closes the open issue it links.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        int_code, str_log, as arranged.
    """
    int_code, str_log = _reconcile(tmp_path, EVENT_PR="7")
    return int_code, str_log


def test_reconcile_merged_pr_closes_linked_issue_checking_code(
    arranged_reconcile_merged_pr_closes_linked_issue: tuple,
) -> None:
    """Reconcile merged pr closes linked issue checking code."""
    int_code, _ = arranged_reconcile_merged_pr_closes_linked_issue

    assert int_code == 0


def test_reconcile_merged_pr_closes_linked_issue_reporting_gh_issue_close_65_repo(
    arranged_reconcile_merged_pr_closes_linked_issue: tuple,
) -> None:
    """Reconcile merged pr closes linked issue reporting gh issue close 65 repo."""
    _, str_log = arranged_reconcile_merged_pr_closes_linked_issue

    assert "gh issue close 65 --repo o/r" in str_log


def test_reconcile_merged_pr_deletes_branch_with_lease(tmp_path: Path) -> None:
    """The merged branch is deleted only at the sha that merged.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest temporary directory.
    """
    _, str_log = _reconcile(tmp_path)

    assert "git push --force-with-lease=refs/heads/feat-x:aaa111" in str_log


@pytest.fixture
def arranged_reconcile_moved_or_deleted_branch_is(tmp_path: Path, *, str_live_sha: str) -> tuple:
    """Arrange the case below.

    A branch that moved after the merge, or is already gone, is not pushed to.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest temporary directory.
    str_live_sha : str
        The branch's current sha, empty when it is gone.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.
    str_live_sha : str
        Input of the arrangement.

    Returns
    -------
    tuple
        int_code, str_log, as arranged.
    """
    int_code, str_log = _reconcile(tmp_path, STUB_LIVE_SHA=str_live_sha)
    return int_code, str_log


@pytest.mark.parametrize("str_live_sha", ["bbb222", ""])
def test_reconcile_moved_or_deleted_branch_is_left_alone_checking_code(
    arranged_reconcile_moved_or_deleted_branch_is: tuple, *, str_live_sha: str
) -> None:
    """Reconcile moved or deleted branch is left alone checking code."""
    int_code, _ = arranged_reconcile_moved_or_deleted_branch_is

    assert int_code == 0


@pytest.mark.parametrize("str_live_sha", ["bbb222", ""])
def test_reconcile_moved_or_deleted_branch_is_left_alone_not_reporting_git_push(
    arranged_reconcile_moved_or_deleted_branch_is: tuple, *, str_live_sha: str
) -> None:
    """Reconcile moved or deleted branch is left alone not reporting git push."""
    _, str_log = arranged_reconcile_moved_or_deleted_branch_is

    assert "git push" not in str_log


@pytest.fixture
def arranged_reconcile_unmerged_pr_is_ignored(tmp_path: Path) -> tuple:
    """Arrange this case: a PR closed without merging keeps its issue open.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        int_code, str_log, as arranged.
    """
    int_code, str_log = _reconcile(tmp_path, EVENT_PR="7", STUB_STATE="CLOSED")
    return int_code, str_log


def test_reconcile_unmerged_pr_is_ignored_checking_code(
    arranged_reconcile_unmerged_pr_is_ignored: tuple,
) -> None:
    """Reconcile unmerged pr is ignored checking code."""
    int_code, _ = arranged_reconcile_unmerged_pr_is_ignored

    assert int_code == 0


def test_reconcile_unmerged_pr_is_ignored_not_reporting_gh_issue_close(
    arranged_reconcile_unmerged_pr_is_ignored: tuple,
) -> None:
    """Reconcile unmerged pr is ignored not reporting gh issue close."""
    _, str_log = arranged_reconcile_unmerged_pr_is_ignored

    assert "gh issue close" not in str_log


@pytest.mark.parametrize(
    "str_call",
    [
        "pr list",
        "--json state ",
        "--json closingIssuesReferences",
        "issue view",
        "issue close",
        "--json isCrossRepository",
        "matching-refs",
        "git push",
    ],
)
def test_reconcile_failed_call_fails_the_run(tmp_path: Path, *, str_call: str) -> None:
    """A call that fails (such as an unknown ``--json`` field) is never a silent no-op.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest temporary directory.
    str_call : str
        The ``gh`` or ``git`` call that fails.
    """
    int_code, _ = _reconcile(tmp_path, STUB_FAIL=str_call)

    assert int_code == 1
