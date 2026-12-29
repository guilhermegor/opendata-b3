"""Integration tests for ``bin/check_specs_structure.sh``, run as a subprocess."""

import os
from pathlib import Path
import shutil
import subprocess

import pytest


_PATH_SCRIPT = Path(__file__).resolve().parents[2] / "bin" / "check_specs_structure.sh"
_STR_BASH = shutil.which("bash") or "bash"


@pytest.fixture
def path_feature(tmp_path: Path) -> Path:
    """Return the only feature of a valid ``.specs/`` tree.

    Returns
    -------
    pathlib.Path
        The feature directory, with a design, a tracker and two PR bodies.
    """
    path_feature = tmp_path / ".specs" / "features" / "one-thing"
    path_feature.mkdir(parents=True)
    (tmp_path / ".specs" / "CLAUDE.md").write_bytes(b"@AGENTS.md\n")
    (path_feature / "design.md").write_bytes(b"# One thing\n")
    (path_feature / "tasks.md").write_bytes(
        b"- [ ] a\n-  [~] feat/b\n1.\t[x] c\n- [Design](design.md)\n- [Plan][plan]\n"
        b"- ~~~md\n  - [?] fenced in an item\n  ~~~\n- ```x``` inline\n"
        b"    - [ ] nested\n\ntext\n\n    - [?] indented code\n\n-     - [?] code in an item\n"
    )
    (path_feature / "pr.md").write_bytes(b"body\n")
    (path_feature / "pr-1-ready.md").write_bytes(b"body\n")
    return path_feature


def _check(*tuple_args: str) -> subprocess.CompletedProcess:
    """Run the script and return its status, with both streams in ``stdout``.

    Parameters
    ----------
    *tuple_args : str
        The script's arguments.

    Returns
    -------
    subprocess.CompletedProcess
        The finished run.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(_PATH_SCRIPT), *tuple_args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        check=False,
    )


def test_a_valid_tree_passes(path_feature: Path) -> None:
    """Spacing after the list marker varies; links and code blocks hold no task marker."""
    cls_run = _check("--root", str(path_feature.parents[2]))

    assert (cls_run.returncode, "layout is valid" in cls_run.stdout) == (0, True)


def test_a_word_that_starts_with_pr_is_no_pr_body(path_feature: Path) -> None:
    """A feature may keep a page such as ``pricing.md``."""
    (path_feature / "pricing.md").write_bytes(b"prices\n")

    assert _check("--root", str(path_feature.parents[2])).returncode == 0


def test_the_status_lines_use_the_shared_helper(path_feature: Path) -> None:
    """``bin/`` prints its status through ``print_status`` of ``lib/common.sh``."""
    (path_feature / "pr_draft.md").write_bytes(b"body\n")
    cls_run = _check("--root", str(path_feature.parents[2]))

    int_the_finding_and_the_total = 2
    assert cls_run.stdout.count("[\u2717]") == int_the_finding_and_the_total


@pytest.mark.parametrize("str_name", ["pr.old.md", "pr_draft.md", "pr-1.md", "PR.md"])
def test_a_malformed_pr_body_name_is_refused(path_feature: Path, *, str_name: str) -> None:
    """Only ``pr.md`` and ``pr-<N>-<slug>.md`` name a PR body."""
    (path_feature / "pr.md").unlink()
    (path_feature / str_name).write_bytes(b"body\n")
    cls_run = _check("--root", str(path_feature.parents[2]))

    assert (cls_run.returncode, f"{str_name} is not pr.md or" in cls_run.stdout) == (1, True)


@pytest.mark.parametrize(
    "str_task",
    [
        "- [?] a",
        "-  [?] a",
        "-\t[?] a",
        "-  [~] agent-7",
        "- a\n    - [?] nested",
        "- a\n    - b\n\n        - [?] nested twice",
        "- ~~~\n  code\n  ~~~\n- [?] after a fence",
    ],
)
def test_an_invalid_task_marker_is_refused(path_feature: Path, *, str_task: str) -> None:
    """More space after the list marker does not hide a bad marker."""
    (path_feature / "tasks.md").write_bytes(f"{str_task}\n".encode())
    cls_run = _check("--root", str(path_feature.parents[2]))

    assert (cls_run.returncode, "markers are [ ]" in cls_run.stdout) == (1, True)


@pytest.mark.skipif(os.name == "nt", reason="Windows has no newline in a file name")
@pytest.mark.parametrize(
    "str_path",
    [
        "features/one-thing\nBad_Name/plan.md",
        "features/one-thing/pr.old\npr.md",
        "backlog/one-thing_20261227_010000.md\nwrong.md",
        "backlog/one-thing_20261227_010000.md\n",
    ],
)
def test_a_name_with_a_newline_is_refused(path_feature: Path, *, str_path: str) -> None:
    """One valid line does not make the whole name valid."""
    path_file = path_feature.parents[1] / str_path
    path_file.parent.mkdir(exist_ok=True)
    path_file.write_bytes(b"x\n")

    assert _check("--root", str(path_feature.parents[2])).returncode == 1


@pytest.mark.parametrize("str_name", ["features", "backlog", "_lessons"])
def test_a_file_in_place_of_a_directory_is_refused(tmp_path: Path, *, str_name: str) -> None:
    """The checks of a directory's content would otherwise be skipped."""
    (tmp_path / ".specs").mkdir()
    (tmp_path / ".specs" / "CLAUDE.md").write_bytes(b"@AGENTS.md\n")
    (tmp_path / ".specs" / str_name).write_bytes(b"")
    cls_run = _check("--root", str(tmp_path))

    assert (cls_run.returncode, f".specs/{str_name} is not a directory" in cls_run.stdout) == (
        1,
        True,
    )


@pytest.mark.parametrize(
    ("tuple_args", "str_diagnostic"),
    [
        (("--root",), "--root needs an existing directory (got '')"),
        (("--root", "no-such-dir"), "--root needs an existing directory (got 'no-such-dir')"),
        (("extra",), "unexpected argument 'extra'"),
    ],
)
def test_malformed_arguments_are_refused(
    tuple_args: tuple[str, ...], *, str_diagnostic: str
) -> None:
    """A bad command line is an error of its own, and the message names the argument."""
    cls_run = _check(*tuple_args)

    assert (cls_run.returncode, str_diagnostic in cls_run.stdout) == (2, True)
