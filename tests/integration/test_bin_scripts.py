"""Integration tests for the project's shared ``bin/`` shell seams.

Bash scripts have no conventional unit test, so this project maps the
tests-with-every-change rule onto shell like this:

- **Unit gate** = ``shellcheck --severity=warning --exclude=SC1091`` + ``bash -n``
  (run by ``bin/lint_shell.sh`` and the ``lint-shell`` pre-commit hook).
- **Integration** = invoke the script via ``subprocess`` and assert on observable
  behaviour (exit code, a created file/dir, a status line) — this module.

See ``tests/CLAUDE.md`` (Testing shell scripts) for the convention. Two seams are
covered: ``bin/poetry_exec.sh`` (the Poetry resolver wrapper every recipe routes
through) and ``bin/precommit.sh`` (hook install that must skip gracefully off a git
work tree instead of aborting ``init``).
"""

from collections.abc import Mapping
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from types import MappingProxyType

from packaging.requirements import Requirement
import pytest
import yaml


_STR_GIT = shutil.which("git")
_STR_BASH = shutil.which("bash") or "bash"

_MAPPING_NO_EXTRA_ENV: Mapping[str, str] = MappingProxyType({})


def _skip_unless(bool_available: bool, *, str_reason: str) -> None:
    """Skip the calling test when a capability discovered AT RUNTIME is missing.

    Only for conditions that cannot be known at import time (what a subprocess actually did).
    Anything knowable up front belongs in a ``skipif`` decorator instead.

    Parameters
    ----------
    bool_available : bool
        Whether the capability is present.
    str_reason : str
        Message shown for the skip.

    Returns
    -------
    None
    """
    bool_available or pytest.skip(str_reason)


def _materialise_bin_lib(path_bin: Path) -> None:
    """Copy the repo's ``bin/lib`` into a throwaway tree so a sourced lib can run there.

    ⚠️ Copies the WHOLE directory rather than globbing chosen extensions. The lib directory
    holds shell libs plus the Python helpers they invoke — code that used to be inline
    heredocs — and the earlier glob-for-shell-only form built a lib directory that cannot
    exist in a real project, so the test failed on a missing file instead of on the behaviour
    it asserts. copytree cannot miss the next extension somebody adds.

    Parameters
    ----------
    path_bin : pathlib.Path
        The throwaway ``bin`` directory; ``lib`` is created inside it.

    Returns
    -------
    None
    """
    path_source = Path(__file__).resolve().parents[2] / "bin" / "lib"
    shutil.copytree(path_source, path_bin / "lib", dirs_exist_ok=True)


def _bin_script(str_name: str) -> Path:
    """Return the absolute path to a script under the repository's ``bin/``.

    Parameters
    ----------
    str_name : str
        The script filename, e.g. ``poetry_exec.sh``.

    Returns
    -------
    pathlib.Path
        Absolute path to ``bin/<str_name>`` at the repository root.
    """
    return Path(__file__).resolve().parents[2] / "bin" / str_name


def _print_status(str_status: str) -> subprocess.CompletedProcess:
    """Source ``bin/lib/common.sh`` and call ``print_status`` with one status.

    Parameters
    ----------
    str_status : str
        The status word to pass, valid or not.

    Returns
    -------
    subprocess.CompletedProcess
        The completed ``bash -c`` run, with stdout and stderr captured separately.
    """
    path_lib = Path(__file__).resolve().parents[2] / "bin" / "lib" / "common.sh"
    str_bash = shutil.which("bash") or "bash"
    return subprocess.run(  # noqa: S603 - fixed argv
        [str_bash, "-c", f'source "{path_lib}"; print_status {str_status} "probe message"'],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


@pytest.fixture
def cls_result_a_known_status_prints_its_marker() -> object:
    """Arrange this case: a valid status keeps its coloured marker and stays on stdout.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    return _print_status("warning")


def test_a_known_status_prints_its_marker_on_stdout_reporting_probe_message(
    cls_result_a_known_status_prints_its_marker: object,
) -> None:
    """A known status prints its marker on stdout reporting probe message."""
    cls_result = cls_result_a_known_status_prints_its_marker

    assert "probe message" in cls_result.stdout


def test_a_known_status_prints_its_marker_on_stdout_reporting_(
    cls_result_a_known_status_prints_its_marker: object,
) -> None:
    """A known status prints its marker on stdout reporting ."""
    cls_result = cls_result_a_known_status_prints_its_marker

    assert "[!]" in cls_result.stdout


@pytest.fixture
def arranged_an_unknown_status_is_named_on() -> tuple:
    """Arrange this case: a typo'd status must be visibly wrong, not silently downgraded.

    The fallback branch used to print an UNMARKED ``[ ] message`` on stdout, so a
    misspelled ``warn`` rendered exactly like neutral chatter — 35 such calls existed
    across the scaffolds, every one a warning nobody could pick out of the log. The
    branch now routes to stderr and names the offending status.

    Returns
    -------
    tuple
        cls_result, str_actual, as arranged.
    """
    cls_result = _print_status("warn")
    str_actual = cls_result.stdout
    return cls_result, str_actual


def test_an_unknown_status_is_named_on_stderr_not_with_isinstance_str_actual_str(
    arranged_an_unknown_status_is_named_on: tuple,
) -> None:
    """An unknown status is named on stderr not with isinstance str actual str."""
    _, str_actual = arranged_an_unknown_status_is_named_on

    assert isinstance(str_actual, str)


def test_an_unknown_status_is_named_on_stderr_not_printed_with_not_str_actual(
    arranged_an_unknown_status_is_named_on: tuple,
) -> None:
    """An unknown status is named on stderr not printed with not str actual."""
    _, str_actual = arranged_an_unknown_status_is_named_on

    assert not str_actual


def test_an_unknown_status_is_named_on_stderr_not_checking_unknown_status_warn(
    arranged_an_unknown_status_is_named_on: tuple,
) -> None:
    """An unknown status is named on stderr not checking unknown status warn."""
    cls_result, _ = arranged_an_unknown_status_is_named_on

    assert "unknown status 'warn'" in cls_result.stderr


def test_an_unknown_status_is_named_on_stderr_not_printed_reporting_probe_message(
    arranged_an_unknown_status_is_named_on: tuple,
) -> None:
    """An unknown status is named on stderr not printed reporting probe message."""
    cls_result, _ = arranged_an_unknown_status_is_named_on

    assert "probe message" in cls_result.stderr


def _run(
    str_script: str,
    *args: str,
    cwd: Path | None = None,
    dict_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a ``bin/`` script via bash and capture stdout/stderr separately.

    Parameters
    ----------
    str_script : str
        The script filename under ``bin/``.
    args : str
        Arguments forwarded to the script.
    cwd : pathlib.Path or None, optional
        Working directory to run from; defaults to the current directory.
    dict_env : dict of {str: str} or None, optional
        Extra environment variables layered on top of the current environment; ``None``
        inherits the environment unchanged.

    Returns
    -------
    subprocess.CompletedProcess[str]
        The finished process with decoded ``stdout`` and ``stderr``.
    """
    str_bash = shutil.which("bash") or "bash"
    dict_full_env = {**os.environ, **dict_env} if dict_env else None
    return subprocess.run(  # noqa: S603 - fixed argv
        [str_bash, str(_bin_script(str_script)), *args],
        capture_output=True,
        encoding="utf-8",
        check=False,
        cwd=str(cwd) if cwd is not None else None,
        env=dict_full_env,
    )


def test_poetry_exec_no_args_exits_with_usage_error() -> None:
    """No arguments yields exit code 2 and a usage message routed to stderr."""
    cls_result = _run("poetry_exec.sh")

    assert cls_result.returncode == 2
    assert "Usage" in cls_result.stderr
    str_actual = cls_result.stdout
    assert isinstance(str_actual, str)
    assert not str_actual


@pytest.fixture
def arranged_poetry_exec_version_keeps_stdout_clean() -> tuple:
    """Arrange the case below.

    ``version -s`` returns only the version on stdout; chatter goes to stderr.

    Returns
    -------
    tuple
        cls_result, str_version, as arranged.
    """
    cls_result = _run("poetry_exec.sh", "version", "-s")
    _skip_unless(
        cls_result.returncode == 0,
        str_reason="Poetry could not be resolved -- offline/CI integration guard only",
    )
    str_version = cls_result.stdout.strip()
    return cls_result, str_version


def test_poetry_exec_version_keeps_stdout_clean_with_str_version(
    arranged_poetry_exec_version_keeps_stdout_clean: tuple,
) -> None:
    """Poetry exec version keeps stdout clean with str version."""
    _, str_version = arranged_poetry_exec_version_keeps_stdout_clean

    assert str_version


def test_poetry_exec_version_keeps_stdout_clean_not_naming_n(
    arranged_poetry_exec_version_keeps_stdout_clean: tuple,
) -> None:
    """Poetry exec version keeps stdout clean not naming n."""
    _, str_version = arranged_poetry_exec_version_keeps_stdout_clean

    assert "\n" not in str_version


def test_poetry_exec_version_keeps_stdout_clean_not_reporting_detected_os(
    arranged_poetry_exec_version_keeps_stdout_clean: tuple,
) -> None:
    """Poetry exec version keeps stdout clean not reporting detected os."""
    cls_result, _ = arranged_poetry_exec_version_keeps_stdout_clean

    assert "Detected OS" not in cls_result.stdout


def test_poetry_exec_version_keeps_stdout_clean_reporting_detected_os(
    arranged_poetry_exec_version_keeps_stdout_clean: tuple,
) -> None:
    """Poetry exec version keeps stdout clean reporting detected os."""
    cls_result, _ = arranged_poetry_exec_version_keeps_stdout_clean

    assert "Detected OS" in cls_result.stderr


def test_precommit_skips_gracefully_off_git_tree(tmp_path: Path) -> None:
    """Run outside a git work tree, the script skips without aborting or creating a repo.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest-provided throwaway directory used as a non-git work tree.
    """
    cls_result = _run("precommit.sh", cwd=tmp_path)

    assert cls_result.returncode == 0
    assert not (tmp_path / ".git").exists()
    str_output = cls_result.stdout + cls_result.stderr
    assert "skipping pre-commit hooks" in str_output


@pytest.fixture
def arranged_precommit_registers_safe_directory_for_shared(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A dubious-ownership work tree self-heals: the script registers a git safe.directory.

    Simulates a shared / network checkout owned by another user via
    ``GIT_TEST_ASSUME_DIFFERENT_OWNER=1`` plus a throwaway global git config, then asserts the
    script registered the tree (git's own suggested path) instead of mis-detecting it as "no
    repo". The final hook-install step may fail offline (no Poetry), but the safe.directory
    write happens first in ``ensure_git_repo``, so the assertion holds regardless of exit code.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest throwaway dir; a real git work tree is initialised inside it.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        path_repo, str_output, str_cfg, as arranged.
    """
    _skip_unless(_STR_GIT is not None, str_reason="git not available -- integration guard only")
    path_repo = tmp_path / "repo"
    path_repo.mkdir()
    path_home = tmp_path / "home"
    path_home.mkdir()
    path_global_cfg = path_home / ".gitconfig"
    subprocess.run(  # noqa: S603 - fixed argv
        [str(_STR_GIT), "init", "-q", str(path_repo)], check=True
    )
    dict_env = {
        "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1",
        "GIT_CONFIG_GLOBAL": str(path_global_cfg),
        "HOME": str(path_home),
    }
    cls_result = _run("precommit.sh", cwd=path_repo, dict_env=dict_env)
    str_output = cls_result.stdout + cls_result.stderr
    _skip_unless(
        "dubious ownership" in str_output or path_global_cfg.exists(),
        str_reason="git build does not honour GIT_TEST_ASSUME_DIFFERENT_OWNER -- guard only",
    )
    str_cfg = path_global_cfg.read_text(encoding="utf-8") if path_global_cfg.exists() else ""
    return path_repo, str_output, str_cfg


def test_precommit_registers_safe_directory_for_shared_worktree_naming_safe(
    arranged_precommit_registers_safe_directory_for_shared: tuple,
) -> None:
    """Precommit registers safe directory for shared worktree naming safe."""
    _, _, str_cfg = arranged_precommit_registers_safe_directory_for_shared

    assert "safe" in str_cfg


def test_precommit_registers_safe_directory_for_shared_with_str_path_repo_in_str(
    arranged_precommit_registers_safe_directory_for_shared: tuple,
) -> None:
    """Precommit registers safe directory for shared with str path repo in str."""
    path_repo, _, str_cfg = arranged_precommit_registers_safe_directory_for_shared

    assert str(path_repo) in str_cfg or "%(prefix)" in str_cfg


def test_precommit_registers_safe_directory_for_not_reporting_no_git_repository_here(
    arranged_precommit_registers_safe_directory_for_shared: tuple,
) -> None:
    """Precommit registers safe directory for not reporting no git repository here."""
    _, str_output, _ = arranged_precommit_registers_safe_directory_for_shared

    assert "No git repository here" not in str_output


def _run_prune(tmp_path: Path, *, str_backend: str) -> list[str]:
    """Source ``pip_fallback.sh`` and prune a requirements file for one ``DB_BACKEND``.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Temporary directory standing in for the project root (holds ``.env``).
    str_backend : str
        The ``DB_BACKEND`` value to write into ``.env``.

    Returns
    -------
    list of str
        The requirement lines that survived pruning.
    """
    path_lib = Path(__file__).resolve().parents[2] / "bin" / "lib"
    path_req = tmp_path / "req.txt"
    (tmp_path / ".env").write_text(f"DB_BACKEND={str_backend}\n", encoding="utf-8")
    path_req.write_text(
        "beartype>=0.22\npandas>=2.0\npyodbc>=5.0\noracledb>=2.0\n"
        "psycopg>=3.1\nmysql-connector-python>=8.3,<9.0\n",
        encoding="utf-8",
    )
    str_bash = _STR_BASH
    str_script = (
        f'export PROJECT_ROOT="{tmp_path}"; '
        f'source "{path_lib}/common.sh"; source "{path_lib}/bootstrap.sh"; '
        f'source "{path_lib}/pip_fallback.sh"; '
        f'pip_fallback_prune_unused_db_drivers "{path_req}"'
    )
    subprocess.run([str_bash, "-c", str_script], check=True, capture_output=True)  # noqa: S603 - fixed argv
    return [line for line in path_req.read_text(encoding="utf-8").splitlines() if line]


def test_prune_drops_every_db_driver_for_sqlite(tmp_path: Path) -> None:
    """A SQLite project asks the index for no DB driver at all.

    This is the regression that motivated the change: the tiers declare all four drivers
    unconditionally, so a SQLite project fetched ``mysql-connector-python`` — and a corporate
    index that 403s that one package killed the whole install over a package the project can
    never import.
    """
    list_kept = _run_prune(tmp_path, str_backend="sqlite")
    assert list_kept == ["beartype>=0.22", "pandas>=2.0"]


@pytest.fixture
def list_drivers_prune_keeps_only_the_configured_backends(
    tmp_path: Path, *, str_backend: str
) -> list:
    """Arrange this case: each backend keeps its own driver and drops the other three.

    The negative half matters as much as the positive one: pruning that dropped the driver the
    project actually needs would break the install it exists to protect.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.
    str_backend : str
        Input of the arrangement.

    Returns
    -------
    list
        list_drivers, as arranged.
    """
    list_kept = _run_prune(tmp_path, str_backend=str_backend)
    set_known_drivers = {"pyodbc", "oracledb", "psycopg", "mysql-connector-python"}
    return [line for line in list_kept if line.split(">")[0].split("<")[0] in set_known_drivers]


@pytest.mark.parametrize(
    ("str_backend", "str_driver"),
    [
        ("postgresql", "psycopg"),
        ("mysql", "mysql-connector-python"),
        ("mariadb", "mysql-connector-python"),
        ("mssql", "pyodbc"),
        ("oracle", "oracledb"),
        ("PostgreSQL", "psycopg"),
        ("ORACLE", "oracledb"),
    ],
)
def test_prune_keeps_only_the_configured_backends_driver_with_one_row(
    list_drivers_prune_keeps_only_the_configured_backends: list,
    *,
    str_driver: str,
    str_backend: str,
) -> None:
    """Prune keeps only the configured backends driver with one row."""
    list_drivers = list_drivers_prune_keeps_only_the_configured_backends

    assert len(list_drivers) == 1


@pytest.mark.parametrize(
    ("str_backend", "str_driver"),
    [
        ("postgresql", "psycopg"),
        ("mysql", "mysql-connector-python"),
        ("mariadb", "mysql-connector-python"),
        ("mssql", "pyodbc"),
        ("oracle", "oracledb"),
        ("PostgreSQL", "psycopg"),
        ("ORACLE", "oracledb"),
    ],
)
def test_prune_keeps_only_the_configured_backends_with_list_drivers_0_startswith_str(
    list_drivers_prune_keeps_only_the_configured_backends: list,
    *,
    str_driver: str,
    str_backend: str,
) -> None:
    """Prune keeps only the configured backends with list drivers 0 startswith str."""
    list_drivers = list_drivers_prune_keeps_only_the_configured_backends

    assert list_drivers[0].startswith(str_driver)


_GLYPH_GATES = (
    "check_backlog_ledger.py",
    "check_contract_drift.py",
    "check_docs_code_refs.py",
    "check_docs_sections.py",
    "check_docstrings.py",
    "check_dtypes.py",
    "check_provenance.py",
    "check_typing.py",
    "pr_gate.py",
)


@pytest.fixture
def arranged_gate_reports_a_finding_under_cp1252(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A gate must survive a cp1252 stdout while PRINTING its non-ASCII status glyph.

    Windows defaults stdout to cp1252, which cannot encode ``❌``, so the script died with
    UnicodeEncodeError before reporting anything — and because these back an ``always_run``
    pre-commit hook, that crash blocked every commit from a Windows checkout instead of
    failing the file under check.

    The violation is deliberate: a gate run over clean sources prints no glyph and would pass
    this test with the fix removed. ``PYTHONIOENCODING`` turns an OS-specific defect into an
    ordinary local test.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_run, str_output, as arranged.
    """
    path_src = tmp_path / "src"
    path_src.mkdir()
    (path_src / "loader.py").write_text('dict_dtypes = {"amount": "float64"}\n', encoding="utf-8")
    dict_env = dict(os.environ)
    dict_env["PYTHONIOENCODING"] = "cp1252"
    cls_run = subprocess.run(  # noqa: S603 - fixed argv
        [sys.executable, str(_bin_script("check_dtypes.py"))],
        cwd=tmp_path,
        env=dict_env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    str_output = (cls_run.stdout or "") + (cls_run.stderr or "")
    return cls_run, str_output


def test_gate_reports_a_finding_under_cp1252_stdout_not_reporting_unicodeencodeerror(
    arranged_gate_reports_a_finding_under_cp1252: tuple,
) -> None:
    """Gate reports a finding under cp1252 stdout not reporting unicodeencodeerror."""
    _, str_output = arranged_gate_reports_a_finding_under_cp1252

    assert "UnicodeEncodeError" not in str_output


def test_gate_reports_a_finding_under_cp1252_stdout_exit_code(
    arranged_gate_reports_a_finding_under_cp1252: tuple,
) -> None:
    """Gate reports a finding under cp1252 stdout exit code."""
    cls_run, _ = arranged_gate_reports_a_finding_under_cp1252

    assert cls_run.returncode == 1, "the gate must still report the violation, not crash"


@pytest.mark.parametrize("str_script", _GLYPH_GATES)
def test_every_glyph_printing_gate_reconfigures_its_streams(str_script: str) -> None:
    """Structural sweep: the whole family carries the fix, not just the one that was caught.

    A shared-shape defect is never in one file, and only one of these is cheap to execute
    end-to-end (the others reach the network or the GitHub API), so the family is held to the
    convention structurally while the mechanism above is proven for real once.
    """
    str_source = _bin_script(str_script).read_text(encoding="utf-8")
    str_main = str_source.split('if __name__ == "__main__":')[-1]
    assert 'reconfigure(encoding="utf-8"' in str_main, (
        f"{str_script} prints status glyphs but never reconfigures stdout/stderr"
    )


_CA_ENV_VARS = ("PIP_CERT", "REQUESTS_CA_BUNDLE", "SSL_CERT_FILE", "CURL_CA_BUNDLE")


def _fake_pem(str_marker: str) -> str:
    """Build a syntactically valid PEM block whose body identifies it.

    Parameters
    ----------
    str_marker : str
        A base64-safe token embedded in the certificate body so the test can find it.

    Returns
    -------
    str
        One ``BEGIN/END CERTIFICATE`` block.
    """
    return f"-----BEGIN CERTIFICATE-----\n{str_marker}\n-----END CERTIFICATE-----\n"


def test_corporate_ca_bundle_is_a_union_not_a_replacement(tmp_path: Path) -> None:
    """The generated bundle must ADD the corporate CA to the existing trust, never replace it.

    Pointing SSL_CERT_FILE/REQUESTS_CA_BUNDLE/PIP_CERT at the corporate CA alone narrows the
    trust store to one certificate, so every TLS connection not through the proxy breaks —
    measured, Poetry went from "0 candidates" to "All attempts to connect to pypi.org failed"
    BECAUSE the helper ran.

    The certificate COUNT is the assertion that distinguishes a union from a replacement: both
    implementations write a file containing the corporate CA, and only the union keeps the
    rest.
    """
    path_bin = tmp_path / "bin"
    _materialise_bin_lib(path_bin)

    path_corporate = path_bin / "corporate_ca.pem"
    path_corporate.write_text(_fake_pem("Q09SUE9SQVRFQ0E="), encoding="utf-8")
    path_host = tmp_path / "host_bundle.pem"
    path_host.write_text(_fake_pem("SE9TVEJVTkRMRQ=="), encoding="utf-8")

    path_certifi = tmp_path / "certifi_bundle.pem"
    path_certifi.write_text(_fake_pem("Q0VSVElGSUNB"), encoding="utf-8")
    _write(tmp_path / "certifi.py", str_text=f"def where():\n    return {str(path_certifi)!r}\n")

    dict_env = dict(os.environ)
    dict_env["PIP_CERT"] = str(path_host)
    dict_env["PYTHONPATH"] = str(tmp_path)
    str_bash = shutil.which("bash") or "bash"
    str_script = (
        f'source "{path_bin}/lib/common.sh"; source "{path_bin}/lib/bootstrap.sh"; '
        f'BIN_DIR="{path_bin}"; PYTHON="$(command -v python3 || command -v python)"; '
        f'CA_BUNDLE_PEM="{path_bin}/ca_bundle.pem"; '
        f'build_union_ca_bundle "{path_corporate}"'
    )
    cls_run = subprocess.run(  # noqa: S603 - fixed argv
        [str_bash, "-c", str_script],
        env=dict_env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert cls_run.returncode == 0, cls_run.stderr

    str_bundle = (path_bin / "ca_bundle.pem").read_text(encoding="utf-8")
    assert "Q09SUE9SQVRFQ0E=" in str_bundle, "the corporate CA must be in the bundle"
    assert "SE9TVEJVTkRMRQ==" in str_bundle, "the host's existing bundle must survive"
    assert "Q0VSVElGSUNB" in str_bundle, "certifi's roots must be in the bundle"
    assert str_bundle.count("BEGIN CERTIFICATE") > 2


@pytest.fixture
def arranged_bundle_construction_refuses_when_only_the(tmp_path: Path) -> tuple:
    """Arrange the case below.

    With no certifi and no host bundle, writing the file would narrow the trust store.

    A union of exactly one source is a replacement wearing the word "union" — the same defect
    this function exists to remove, reached from the other direction. It must fail loudly so
    the caller leaves TLS settings untouched, rather than write a one-certificate bundle that
    breaks every connection not through the proxy.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        path_bin, cls_run, as arranged.
    """
    path_bin = tmp_path / "bin"
    _materialise_bin_lib(path_bin)
    path_corporate = path_bin / "corporate_ca.pem"
    path_corporate.write_text(_fake_pem("Q09SUE9SQVRFQ0E="), encoding="utf-8")
    dict_env = {k: v for k, v in os.environ.items() if k not in _CA_ENV_VARS}
    path_sitecustomize = tmp_path / "sitecustomize.py"
    path_sitecustomize.write_text(
        "import sys\n"
        "from importlib.abc import MetaPathFinder\n"
        "class _Block(MetaPathFinder):\n"
        "    def find_spec(self, fullname, path=None, target=None):\n"
        "        if fullname in ('certifi', 'pip._vendor.certifi'):\n"
        "            raise ModuleNotFoundError(fullname)\n"
        "        return None\n"
        "sys.meta_path.insert(0, _Block())\n",
        encoding="utf-8",
    )
    dict_env["PYTHONPATH"] = str(tmp_path)
    str_bash = shutil.which("bash") or "bash"
    str_script = (
        f'source "{path_bin}/lib/common.sh"; source "{path_bin}/lib/bootstrap.sh"; '
        f'BIN_DIR="{path_bin}"; PYTHON="$(command -v python3 || command -v python)"; '
        f'CA_BUNDLE_PEM="{path_bin}/ca_bundle.pem"; '
        f'build_union_ca_bundle "{path_corporate}"'
    )
    cls_run = subprocess.run(  # noqa: S603 - fixed argv
        [str_bash, "-c", str_script],
        env=dict_env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return path_bin, cls_run


def test_bundle_construction_refuses_when_only_the_corporate_ca_is_exit_code(
    arranged_bundle_construction_refuses_when_only_the: tuple,
) -> None:
    """Bundle construction refuses when only the corporate ca is exit code."""
    _, cls_run = arranged_bundle_construction_refuses_when_only_the

    assert cls_run.returncode != 0, "a corporate-only bundle must not be written"


def test_bundle_construction_refuses_when_only_the_with_not_path_bin_ca_bundle(
    arranged_bundle_construction_refuses_when_only_the: tuple,
) -> None:
    """Bundle construction refuses when only the with not path bin ca bundle."""
    path_bin, _ = arranged_bundle_construction_refuses_when_only_the

    assert not (path_bin / "ca_bundle.pem").exists()


def test_bundle_construction_refuses_when_only_the_reporting_narrows_the_trust_store(
    arranged_bundle_construction_refuses_when_only_the: tuple,
) -> None:
    """Bundle construction refuses when only the reporting narrows the trust store."""
    _, cls_run = arranged_bundle_construction_refuses_when_only_the

    assert "narrows the trust store" in cls_run.stderr


def test_corporate_ca_wiring_never_disables_verification_for_pypi() -> None:
    """PIP_TRUSTED_HOST must not be exported — it defeats the bundle being built.

    Trusting a host outright skips certificate verification for it, so shipping both is worse
    than shipping neither: the bundle looks like the control while the trusted-host list is
    what actually decides.
    """
    str_source = (Path(__file__).resolve().parents[2] / "bin" / "lib" / "bootstrap.sh").read_text(
        encoding="utf-8"
    )
    assert "export PIP_TRUSTED_HOST" not in str_source


@pytest.mark.skipif(os.name == "nt", reason="this asserts the non-Windows refusal path")
def test_get_corporate_ca_refuses_with_guidance_off_windows(tmp_path: Path) -> None:
    """On a non-Windows host the script refuses and names the system trust store.

    The rewrite deliberately removed the old behaviour of opening a TLS connection with
    verification disabled and saving whatever certificate the network presented — that
    captured the LEAF, not the CA, and trusted whatever a hostile network offered. There is
    no automatic substitute off Windows, so refusing with the path to the OS bundle is the
    feature, and this pins it: a future edit that silently "restores" extraction would fail
    here rather than in production behind a proxy.
    """
    cls_result = _run("get_corporate_ca.sh", cwd=tmp_path)

    assert cls_result.returncode != 0, "the script must not report success without a pem"
    str_output = cls_result.stdout + cls_result.stderr
    assert "Windows only" in str_output
    assert "ca-certificates.crt" in str_output or "ca-bundle.crt" in str_output
    assert not (tmp_path / "bin" / "corporate_ca.pem").exists()


def _init_repo_with_one_commit(path_repo: Path) -> str:
    """Create a git work tree with one commit and return the resolved ``git`` binary.

    Parameters
    ----------
    path_repo : pathlib.Path
        Directory to initialise as a git work tree; created if absent.

    Returns
    -------
    str
        Absolute path to the ``git`` executable.
    """
    _skip_unless(_STR_GIT is not None, str_reason="git not available -- integration guard only")
    str_git = str(_STR_GIT)

    path_repo.mkdir(parents=True, exist_ok=True)
    list_identity = ["-c", "user.email=t@t.invalid", "-c", "user.name=t"]
    dict_env = _clean_git_env()
    subprocess.run(  # noqa: S603 - fixed argv
        [str_git, "init", "-q", str(path_repo)], check=True, env=dict_env
    )
    (path_repo / "seed.txt").write_text("seed\n", encoding="utf-8")
    subprocess.run(  # noqa: S603 - fixed argv
        [str_git, "-C", str(path_repo), "add", "seed.txt"], check=True, env=dict_env
    )
    list_commit = [str_git, "-C", str(path_repo), *list_identity]
    list_commit += ["commit", "-q", "--no-verify", "-m", "seed"]
    subprocess.run(  # noqa: S603 - fixed argv
        list_commit, check=True, capture_output=True, env=dict_env
    )
    return str_git


def test_clean_index_guard_allows_a_push_with_an_empty_index(tmp_path: Path) -> None:
    """The routine case -- nothing staged -- must pass, or the guard gets disabled.

    This is the half that decides whether the guard survives: it fires on a POPULATED index,
    never on a merely dirty tree, so an unstaged edit while pushing (which is normal) is not
    blocked.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest throwaway dir holding the git work tree.
    """
    path_repo = tmp_path / "repo"
    _init_repo_with_one_commit(path_repo)
    (path_repo / "seed.txt").write_text("edited\n", encoding="utf-8")

    cls_result = _run("check_clean_index.sh", cwd=path_repo)

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def test_clean_index_guard_blocks_a_populated_index(tmp_path: Path) -> None:
    """The should-fail proof: staged-but-uncommitted work stops the push.

    A guard that has never been observed failing is indistinguishable from one wired to a
    condition that cannot occur, so the negative control is the test that matters here. The
    staged file is named in the output, because the whole point is that the rejected commit
    left work behind that nobody was told about.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest throwaway dir holding the git work tree.
    """
    path_repo = tmp_path / "repo"
    str_git = _init_repo_with_one_commit(path_repo)
    (path_repo / "left_behind.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(  # noqa: S603 - fixed argv
        [str_git, "-C", str(path_repo), "add", "left_behind.py"], check=True
    )

    cls_result = _run("check_clean_index.sh", cwd=path_repo)

    assert cls_result.returncode != 0, "a populated index must block the push"
    str_output = cls_result.stdout + cls_result.stderr
    assert "REJECTED" in str_output
    assert "left_behind.py" in str_output
    assert "--no-verify" in str_output


def test_clean_index_guard_is_inert_off_a_git_tree(tmp_path: Path) -> None:
    """Outside a git work tree there is nothing to guard, and the hook must never block.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest throwaway dir that is deliberately not a git repository.
    """
    cls_result = _run("check_clean_index.sh", cwd=tmp_path)

    assert cls_result.returncode == 0


@pytest.fixture
def str_output_poe_exec_resolves_the_print_status(tmp_path: Path) -> str:
    """Arrange the case below.

    ``poe_exec.sh`` must source the lib defining ``print_status``, which it calls.

    Inherited from the ``tasks.sh`` test this replaces, because the DEFECT outlived the file.
    Measured then: ``./tasks.sh init`` exited **127** at ``enable_repo_rules`` with
    ``print_status: command not found``, so its last two steps never ran in any scaffolded
    project -- and the Makefile was unaffected, its recipes shelling out to ``bin/*.sh`` which
    source the lib themselves. The break was therefore invisible from the interface most people
    used.

    ``poe_exec.sh`` now occupies that seat: it is the entry point every hook and workflow goes
    through, and its unresolved-Poe path is nothing but ``print_status`` calls -- the branch that
    runs on the machine LEAST able to diagnose it. An unsourced lib would turn a readable
    "install poe like this" into ``command not found``.

    The stub Poetry answers ``--version`` and fails everything else, so a machine with neither
    tool never reaches the branch that installs Poetry from the network.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest throwaway dir that holds the stub.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    str
        str_output, as arranged.
    """
    path_stub = _write(tmp_path / "poetry", str_text='#!/bin/bash\n[ "$1" = --version ]\n')
    path_stub.chmod(0o755)
    str_bash = shutil.which("bash") or "bash"
    path_exec = Path(__file__).resolve().parents[2] / "bin" / "poe_exec.sh"
    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [str_bash, str(path_exec), "--version"],
        capture_output=True,
        encoding="utf-8",
        check=False,
        cwd=str(path_exec.parents[1]),
        env={**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"},
    )
    return cls_result.stdout + cls_result.stderr


def test_poe_exec_resolves_the_print_not_reporting_print_status_command_not_found(
    str_output_poe_exec_resolves_the_print_status: str,
) -> None:
    """Poe exec resolves the print not reporting print status command not found."""
    str_output = str_output_poe_exec_resolves_the_print_status

    assert "print_status: command not found" not in str_output


def test_poe_exec_resolves_the_print_status_it_not_reporting_print_status_not_found(
    str_output_poe_exec_resolves_the_print_status: str,
) -> None:
    """Poe exec resolves the print status it not reporting print status not found."""
    str_output = str_output_poe_exec_resolves_the_print_status

    assert "print_status: not found" not in str_output


@pytest.fixture
def str_source_get_corporate_ca_never_disables_tls() -> str:
    """Arrange this case: the script must not reach the network with verification switched off.

    Structural, because the behaviour it excludes cannot be observed from a passing run: the
    previous version set ``CERT_NONE`` and ``check_hostname = False`` to capture a proxy's
    substituted certificate. Reading the OS trust store needs neither.

    Returns
    -------
    str
        str_source, as arranged.
    """
    return _bin_script("get_corporate_ca.sh").read_text(encoding="utf-8")


def test_get_corporate_ca_never_disables_tls_verification_not_naming_cert_none(
    str_source_get_corporate_ca_never_disables_tls: str,
) -> None:
    """Get corporate ca never disables tls verification not naming cert none."""
    str_source = str_source_get_corporate_ca_never_disables_tls

    assert "CERT_NONE" not in str_source


def test_get_corporate_ca_never_disables_tls_verification_not_naming_check_hostname(
    str_source_get_corporate_ca_never_disables_tls: str,
) -> None:
    """Get corporate ca never disables tls verification not naming check hostname."""
    str_source = str_source_get_corporate_ca_never_disables_tls

    assert "check_hostname" not in str_source


def test_get_corporate_ca_never_disables_tls_verification_naming_enum_certificates(
    str_source_get_corporate_ca_never_disables_tls: str,
) -> None:
    """Get corporate ca never disables tls verification naming enum certificates."""
    str_source = str_source_get_corporate_ca_never_disables_tls

    assert "enum_certificates" in str_source


def _stub_poetry(path_dir: Path, *, str_export_body: str) -> dict[str, str]:
    """Put a fake ``poetry`` first on PATH and return the env that selects it.

    ``resolve_poetry`` takes the first ``command -v poetry`` hit, so a stub earlier on PATH
    is how this seam is exercised without a real Poetry install — and without the network.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory the stub is written into (prepended to ``PATH``).
    str_export_body : str
        Shell body run for the ``export`` subcommand; ``--version`` always succeeds.

    Returns
    -------
    dict of {str: str}
        Environment overrides placing the stub ahead of any real Poetry.
    """
    path_stub = path_dir / "poetry"
    path_stub.write_text(
        "#!/usr/bin/env bash\n"
        'if [[ "$1" == "--version" ]]; then echo "Poetry (version 2.4.0)"; exit 0; fi\n'
        'if [[ "$1" == "export" ]]; then\n'
        f"{str_export_body}\n"
        "fi\n"
        "exit 0\n",
        encoding="utf-8",
    )
    path_stub.chmod(0o755)
    return {"PATH": f"{path_dir}{os.pathsep}{os.environ['PATH']}"}


@pytest.fixture
def arranged_export_deps_writes_the_lock_file(tmp_path: Path) -> tuple:
    """Arrange this case: the happy path forwards ``--output`` and reports the artifact it wrote.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        path_out, cls_result, as arranged.
    """
    path_out = tmp_path / "requirements-lock.txt"
    dict_env = _stub_poetry(tmp_path, str_export_body='\tprintf "pandas==2.2.0\\n" >"$5"; exit 0')
    dict_env["OUTPUT_FILE"] = str(path_out)
    cls_result = _run("export_deps.sh", dict_env=dict_env)
    return path_out, cls_result


def test_export_deps_writes_the_lock_file_exit_code(
    arranged_export_deps_writes_the_lock_file: tuple,
) -> None:
    """Export deps writes the lock file exit code."""
    _, cls_result = arranged_export_deps_writes_the_lock_file

    assert cls_result.returncode == 0


def test_export_deps_writes_the_lock_file_checking_path_out_read_text_encoding(
    arranged_export_deps_writes_the_lock_file: tuple,
) -> None:
    """Export deps writes the lock file checking path out read text encoding."""
    path_out, _ = arranged_export_deps_writes_the_lock_file

    assert path_out.read_text(encoding="utf-8") == "pandas==2.2.0\n"


def test_export_deps_writes_the_lock_file_checking_requirements_lock_txt(
    arranged_export_deps_writes_the_lock_file: tuple,
) -> None:
    """Export deps writes the lock file checking requirements lock txt."""
    _, cls_result = arranged_export_deps_writes_the_lock_file

    assert "requirements-lock.txt" in cls_result.stdout + cls_result.stderr


@pytest.fixture
def arranged_export_deps_reprints_what_poetry_said(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A failure must surface Poetry's OWN words, never a guess about discarded output.

    The defect this guards is diagnosing a command whose output you threw away: the original
    handler asserted "the plugin is missing" about text it had sent to /dev/null, and was
    wrong. The message below is the one only Poetry could have produced.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    dict_env = _stub_poetry(
        tmp_path, str_export_body='\techo "The command \\"export\\" does not exist." >&2; exit 1'
    )
    dict_env["OUTPUT_FILE"] = str(tmp_path / "requirements-lock.txt")
    cls_result = _run("export_deps.sh", dict_env=dict_env)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_export_deps_reprints_what_poetry_said_on_failure_exit_code(
    arranged_export_deps_reprints_what_poetry_said: tuple,
) -> None:
    """Export deps reprints what poetry said on failure exit code."""
    cls_result, _ = arranged_export_deps_reprints_what_poetry_said

    assert cls_result.returncode != 0


def test_export_deps_reprints_what_poetry_said_on_naming_the_command_export_does_not(
    arranged_export_deps_reprints_what_poetry_said: tuple,
) -> None:
    """Export deps reprints what poetry said on naming the command export does not."""
    _, str_all = arranged_export_deps_reprints_what_poetry_said

    assert 'The command "export" does not exist.' in str_all


def test_export_deps_reprints_what_poetry_said_on_failure_naming_resolved_poetry(
    arranged_export_deps_reprints_what_poetry_said: tuple,
) -> None:
    """Export deps reprints what poetry said on failure naming resolved poetry."""
    _, str_all = arranged_export_deps_reprints_what_poetry_said

    assert "Resolved Poetry:" in str_all


def test_export_deps_reprints_what_poetry_said_naming_self_add_poetry_plugin_export(
    arranged_export_deps_reprints_what_poetry_said: tuple,
) -> None:
    """Export deps reprints what poetry said naming self add poetry plugin export."""
    _, str_all = arranged_export_deps_reprints_what_poetry_said

    assert "self add poetry-plugin-export" in str_all


_URL_404 = "https://example.invalid/blueprintx/does-not-exist"

DICT_DOCSTRING_SHAPES = {
    "one_line": f'"""A one-line docstring holding {_URL_404} inline."""\n',
    "opening_line": f'"""Summary carrying {_URL_404}.\n\n\tMore prose.\n\t"""\n',
    "closing_line": f'"""Summary.\n\n\tMore prose, then the link {_URL_404}"""\n',
    "body_line": f'"""Summary.\n\n\tThe link sits on its own line: {_URL_404}\n\t"""\n',
    "closing_shares_the_line": f'"""Summary.\n\n\tProse, then the link {_URL_404}"""\n',
}


def _seed_url_cache(path_root: Path, *, str_url: str, str_status: str) -> None:
    """Seed the hook's on-disk cache so the scan resolves offline.

    The cache is keyed by the md5 of the URL (see ``get_cache`` in the hook), and a cache
    hit short-circuits every network path. That makes this an OFFLINE negative control —
    and a sharper one than a live fetch, because only a line the scanner actually read can
    consult the cache at all.

    Parameters
    ----------
    path_root : pathlib.Path
        The directory the hook will run in (the cache is CWD-relative).
    str_url : str
        The URL to pre-resolve.
    str_status : str
        The HTTP status to serve for it, e.g. ``"404"``.

    Returns
    -------
    None
    """
    path_cache = path_root / ".url_check_cache"
    path_cache.mkdir(exist_ok=True)
    str_key = hashlib.md5(str_url.encode()).hexdigest()  # noqa: S324
    (path_cache / str_key).write_text(f"{str_status}\n", encoding="utf-8")


def _run_url_hook(path_root: Path) -> subprocess.CompletedProcess:
    """Run the check-urls hook against a directory.

    Parameters
    ----------
    path_root : pathlib.Path
        Directory to scan; also the hook's CWD, so its cache resolves there.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [shutil.which("bash") or "bash", str(_bin_script("test_urls_docstrings.sh")), "."],
        cwd=path_root,
        capture_output=True,
        encoding="utf-8",
        check=False,
        env={**os.environ, "URL_CHECK_CACHE_DIR": str(path_root / ".url_check_cache")},
    )


@pytest.mark.skipif(_STR_GIT is None, reason="git not available -- integration guard only")
def test_check_urls_uses_the_seeded_cache_inside_a_git_work_tree(tmp_path: Path) -> None:
    """The seeded cache must be read even when the scanned dir is a git work tree.

    Without the ``URL_CHECK_CACHE_DIR`` isolation in ``_run_url_hook`` the hook would look in
    the git common dir, miss the seed and fetch the URL live instead.
    """
    subprocess.run([str(_STR_GIT), "init", "-q", str(tmp_path)], check=True)  # noqa: S603 - fixed argv
    (tmp_path / "module_under_test.py").write_text(
        DICT_DOCSTRING_SHAPES["one_line"], encoding="utf-8"
    )
    _seed_url_cache(tmp_path, str_url=_URL_404, str_status="200")

    cls_result = _run_url_hook(tmp_path)

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


@pytest.fixture
def arranged_check_urls_fails_on_unreachable_url(tmp_path: Path, *, str_shape: str) -> tuple:
    """Arrange this case: a 404 must fail the gate whatever docstring shape holds it.

    ⚠️ Negative control. Before blueprintx#206 the hook `continue`d past every delimiter
    line, so three of these four shapes reported ``All docstring URLs are reachable`` and
    exited 0 — the failure mode this repo writes gates to prevent: a green that asserts a
    check nobody ran.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.
    str_shape : str
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    (tmp_path / "module_under_test.py").write_text(
        DICT_DOCSTRING_SHAPES[str_shape], encoding="utf-8"
    )
    _seed_url_cache(tmp_path, str_url=_URL_404, str_status="404")
    cls_result = _run_url_hook(tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


@pytest.mark.parametrize("str_shape", sorted(DICT_DOCSTRING_SHAPES))
def test_check_urls_fails_on_unreachable_url_in_every_docstring_shape_exit_code(
    arranged_check_urls_fails_on_unreachable_url: tuple, *, str_shape: str
) -> None:
    """Check urls fails on unreachable url in every docstring shape exit code."""
    cls_result, str_all = arranged_check_urls_fails_on_unreachable_url

    assert cls_result.returncode != 0, f"{str_shape} reported clean: {str_all}"


@pytest.mark.parametrize("str_shape", sorted(DICT_DOCSTRING_SHAPES))
def test_check_urls_fails_on_unreachable_url_in_every_docstring_checking_url_404(
    arranged_check_urls_fails_on_unreachable_url: tuple, *, str_shape: str
) -> None:
    """Check urls fails on unreachable url in every docstring checking url 404."""
    _, str_all = arranged_check_urls_fails_on_unreachable_url

    assert _URL_404 in str_all


@pytest.mark.parametrize("str_shape", sorted(DICT_DOCSTRING_SHAPES))
def test_check_urls_fails_on_unreachable_not_naming_all_docstring_urls_are_reachable(
    arranged_check_urls_fails_on_unreachable_url: tuple, *, str_shape: str
) -> None:
    """Check urls fails on unreachable not naming all docstring urls are reachable."""
    _, str_all = arranged_check_urls_fails_on_unreachable_url

    assert "All docstring URLs are reachable" not in str_all


@pytest.fixture
def cls_result_check_urls_passes_when_the_same(tmp_path: Path) -> object:
    """Arrange the case below.

    The positive control: the identical fixture passes when the URL answers 200.

    Without this pair, the test above could be satisfied by a hook that fails on everything.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    (tmp_path / "module_under_test.py").write_text(
        DICT_DOCSTRING_SHAPES["one_line"], encoding="utf-8"
    )
    _seed_url_cache(tmp_path, str_url=_URL_404, str_status="200")
    return _run_url_hook(tmp_path)


def test_check_urls_passes_when_the_same_url_resolves_exit_code(
    cls_result_check_urls_passes_when_the_same: object,
) -> None:
    """Check urls passes when the same url resolves exit code."""
    cls_result = cls_result_check_urls_passes_when_the_same

    assert cls_result.returncode == 0


def test_check_urls_passes_when_the_same_checking_all_docstring_urls_are_reachable(
    cls_result_check_urls_passes_when_the_same: object,
) -> None:
    """Check urls passes when the same checking all docstring urls are reachable."""
    cls_result = cls_result_check_urls_passes_when_the_same

    assert "All docstring URLs are reachable" in cls_result.stdout + cls_result.stderr


def _run_url_hook_with_cache_override(
    path_root: Path, *, path_cache: Path
) -> subprocess.CompletedProcess:
    """Run the check-urls hook with ``URL_CHECK_CACHE_DIR`` pointing at ``path_cache``.

    Parameters
    ----------
    path_root : pathlib.Path
        Directory to scan; also the hook's CWD.
    path_cache : pathlib.Path
        The cache directory the hook is told to use.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [shutil.which("bash") or "bash", str(_bin_script("test_urls_docstrings.sh")), "."],
        cwd=path_root,
        capture_output=True,
        encoding="utf-8",
        check=False,
        env={**os.environ, "URL_CHECK_CACHE_DIR": str(path_cache)},
    )


def test_check_urls_honors_the_cache_dir_override(tmp_path: Path) -> None:
    """A 200 seeded ONLY in the override dir must satisfy the scan.

    The scanned tree and its CWD hold no cache, so a hook that ignored
    ``URL_CHECK_CACHE_DIR`` would fetch the 404 URL live and fail.
    """
    path_proj = tmp_path / "proj"
    path_proj.mkdir()
    (path_proj / "module_under_test.py").write_text(
        DICT_DOCSTRING_SHAPES["one_line"], encoding="utf-8"
    )
    (tmp_path / "elsewhere_parent").mkdir()
    _seed_url_cache(tmp_path / "elsewhere_parent", str_url=_URL_404, str_status="200")

    cls_result = _run_url_hook_with_cache_override(
        path_proj, path_cache=tmp_path / "elsewhere_parent" / ".url_check_cache"
    )

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


@pytest.fixture
def cls_result_check_urls_warns_and_scans_when(tmp_path: Path) -> object:
    """Arrange the case below.

    An uncreatable cache dir must fall back to a temp dir, warn, and still scan.

    The override sits beneath a regular file, so ``mkdir -p`` fails deterministically
    (even as root).

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    path_blocker = tmp_path / "blocker"
    path_blocker.write_text("not a directory", encoding="utf-8")
    path_proj = tmp_path / "proj"
    path_proj.mkdir()
    return _run_url_hook_with_cache_override(path_proj, path_cache=path_blocker / "cache")


def test_check_urls_warns_and_scans_when_the_cache_checking_cache_dir_not_writable(
    cls_result_check_urls_warns_and_scans_when: object,
) -> None:
    """Check urls warns and scans when the cache checking cache dir not writable."""
    cls_result = cls_result_check_urls_warns_and_scans_when

    assert "Cache dir not writable" in cls_result.stdout + cls_result.stderr


def test_check_urls_warns_and_scans_when_the_cache_dir_is_uncreatable_exit_code(
    cls_result_check_urls_warns_and_scans_when: object,
) -> None:
    """Check urls warns and scans when the cache dir is uncreatable exit code."""
    cls_result = cls_result_check_urls_warns_and_scans_when

    assert cls_result.returncode == 0


def test_check_urls_ignores_a_url_outside_any_docstring(tmp_path: Path) -> None:
    """A URL in ordinary code or a ``#`` comment is out of scope and must not fail the gate.

    Scanning the delimiter line widened what the hook reads; this pins that it did not widen
    into non-docstring lines.
    """
    (tmp_path / "module_under_test.py").write_text(
        f'STR_ENDPOINT = "{_URL_404}"  # not a docstring\n', encoding="utf-8"
    )
    _seed_url_cache(tmp_path, str_url=_URL_404, str_status="404")

    cls_result = _run_url_hook(tmp_path)

    assert cls_result.returncode == 0


_STR_BRANCHY = (
    'def branchy(a, b):{marker}\n\t"""Doc."""\n'
    "\tif a:\n\t\treturn 1\n\tif b:\n\t\treturn 2\n\treturn 3\n"
)
_STR_SIMPLE = 'def simple():\n\t"""Doc."""\n\treturn 1\n'


def _seed_tree(path_dir: Path) -> None:
    """Create one tree of the complexity fixture with a complexity-1 filler module.

    Parameters
    ----------
    path_dir : pathlib.Path
        The directory to create and seed.

    Returns
    -------
    None
    """
    path_dir.mkdir(exist_ok=True)
    (path_dir / "filler.py").write_text(_STR_SIMPLE, encoding="utf-8")


def _complexity_tree(path_root: Path, *, str_marker: str = "", str_tree: str = "src") -> None:
    """Materialise a minimal project the complexity gate can run against.

    Parameters
    ----------
    path_root : pathlib.Path
        Directory to build the tree in; becomes the gate's ``--root``.
    str_marker : str
        Text appended to the ``def`` line, e.g. an escape-hatch comment.
    str_tree : str
        Which tree receives the branchy function (``src``, ``tests`` or ``bin``).

    Returns
    -------
    None
    """
    shutil.copy(Path(__file__).resolve().parents[2] / "ruff.toml", path_root / "ruff.toml")
    _seed_tree(path_root / "src")
    _seed_tree(path_root / "tests")
    _seed_tree(path_root / "bin")
    (path_root / str_tree / "under_test.py").write_text(
        _STR_BRANCHY.format(marker=str_marker), encoding="utf-8"
    )


_MAPPING_NO_EXTRA_ENV: Mapping[str, str] = MappingProxyType({})

_RE_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_RE_C901_LINE = re.compile(r"^.*C901.*$", re.MULTILINE)


def _run_complexity(
    path_root: Path, *, dict_extra: Mapping[str, str] = _MAPPING_NO_EXTRA_ENV
) -> subprocess.CompletedProcess:
    """Run the complexity gate against a prepared tree.

    ⚠️ The inherited colour variables are stripped before ``dict_extra`` is applied, so a
    run states its own colour environment rather than inheriting the developer's. Without
    this the tests below are decided by the ambient shell: with ``FORCE_COLOR`` exported,
    the clean-tree and escape-hatch cases went red against a correct gate (blueprintx#254).

    Parameters
    ----------
    path_root : pathlib.Path
        The ``--root`` to scan.
    dict_extra : Mapping[str, str]
        Environment entries layered over the stripped environment.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    dict_env = dict(os.environ)
    dict_env.pop("FORCE_COLOR", None)
    dict_env.pop("CLICOLOR_FORCE", None)
    dict_env.pop("NO_COLOR", None)
    dict_env.update(dict_extra)

    return subprocess.run(  # noqa: S603 - fixed argv
        [
            shutil.which("bash") or "bash",
            str(_bin_script("check_complexity.sh")),
            "--root",
            str(path_root),
        ],
        capture_output=True,
        encoding="utf-8",
        check=False,
        env=dict_env,
    )


@pytest.fixture
def arranged_complexity_gate_fails_on_a_function(tmp_path: Path) -> tuple:
    """Arrange the case below.

    ⚠️ The should-fail control (blueprintx#111): a deliberately complex module must fail.

    Without this, every later assertion is satisfied by a gate that passes everything —
    which is precisely how this gate shipped its first draft green over 79 known violations.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _complexity_tree(tmp_path)
    cls_result = _run_complexity(tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_complexity_gate_fails_on_a_function_over_the_ceiling_exit_code(
    arranged_complexity_gate_fails_on_a_function: tuple,
) -> None:
    """Complexity gate fails on a function over the ceiling exit code."""
    cls_result, _ = arranged_complexity_gate_fails_on_a_function

    assert cls_result.returncode != 0


def test_complexity_gate_fails_on_a_function_over_the_ceiling_naming_branchy(
    arranged_complexity_gate_fails_on_a_function: tuple,
) -> None:
    """Complexity gate fails on a function over the ceiling naming branchy."""
    _, str_all = arranged_complexity_gate_fails_on_a_function

    assert "branchy" in str_all


def test_complexity_gate_fails_on_a_function_over_the_ceiling_naming_c901(
    arranged_complexity_gate_fails_on_a_function: tuple,
) -> None:
    """Complexity gate fails on a function over the ceiling naming c901."""
    _, str_all = arranged_complexity_gate_fails_on_a_function

    assert "C901" in str_all


@pytest.fixture
def cls_result_complexity_gate_passes_a_clean_tree(tmp_path: Path) -> object:
    """Arrange the case below.

    The positive control, and it prints WHAT it checked — a silent gate reads as absent.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    _complexity_tree(tmp_path, str_marker="")
    (tmp_path / "src" / "under_test.py").write_text(_STR_SIMPLE, encoding="utf-8")
    return _run_complexity(tmp_path)


def test_complexity_gate_passes_a_clean_tree_exit_code(
    cls_result_complexity_gate_passes_a_clean_tree: object,
) -> None:
    """Complexity gate passes a clean tree exit code."""
    cls_result = cls_result_complexity_gate_passes_a_clean_tree

    assert cls_result.returncode == 0


def test_complexity_gate_passes_a_clean_tree_reporting_python_file_s(
    cls_result_complexity_gate_passes_a_clean_tree: object,
) -> None:
    """Complexity gate passes a clean tree reporting python file s."""
    cls_result = cls_result_complexity_gate_passes_a_clean_tree

    assert "Python file(s)" in cls_result.stdout


def test_complexity_gate_honours_a_reasoned_escape_hatch(tmp_path: Path) -> None:
    """A validator may keep its branching — with the reason written down."""
    _complexity_tree(tmp_path, str_marker="  # complexity-ok: validator, branching IS the work")

    cls_result = _run_complexity(tmp_path)

    assert cls_result.returncode == 0


@pytest.fixture
def cls_result_complexity_gate_rejects_a_hatch_with(tmp_path: Path) -> object:
    """Arrange this case: a bare marker is not a hatch: the sentence IS the point of the mechanism.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    _complexity_tree(tmp_path, str_marker="  # complexity-ok:")
    return _run_complexity(tmp_path)


def test_complexity_gate_rejects_a_hatch_with_no_reason_exit_code(
    cls_result_complexity_gate_rejects_a_hatch_with: object,
) -> None:
    """Complexity gate rejects a hatch with no reason exit code."""
    cls_result = cls_result_complexity_gate_rejects_a_hatch_with

    assert cls_result.returncode != 0


def test_complexity_gate_rejects_a_hatch_with_no_reason_checking_branchy(
    cls_result_complexity_gate_rejects_a_hatch_with: object,
) -> None:
    """Complexity gate rejects a hatch with no reason checking branchy."""
    cls_result = cls_result_complexity_gate_rejects_a_hatch_with

    assert "branchy" in cls_result.stdout + cls_result.stderr


def test_complexity_gate_applies_a_different_ceiling_per_tree(tmp_path: Path) -> None:
    """The same function fails under src/ (max 2) and passes under bin/ (max 8).

    This is the property that needs TWO ruff invocations: ruff's per-file-ignores can switch
    a rule off for a path but cannot give that path a different max-complexity.
    """
    _complexity_tree(tmp_path, str_tree="bin")
    (tmp_path / "src" / "under_test.py").write_text(_STR_SIMPLE, encoding="utf-8")

    assert _run_complexity(tmp_path).returncode == 0

    _complexity_tree(tmp_path, str_tree="src")
    (tmp_path / "bin" / "under_test.py").write_text(_STR_SIMPLE, encoding="utf-8")

    assert _run_complexity(tmp_path).returncode != 0


@pytest.fixture
def arranged_complexity_gate_reaches_a_verdict_under(tmp_path: Path, *, str_var: str) -> tuple:
    """Arrange this case: ruff's coloured output must never reach the gate's parsing.

    The gate reads ruff's rendered ``path:line:col:`` line and feeds the line number into an
    arithmetic expansion. With colour on, the ANSI escapes travel with the digits and bash
    dies with ``[0m101[36m: syntax error: operand expected`` — a message naming neither ruff,
    nor colour, nor this gate. Measured 2026-08-23: six of six tiers red on a clean tree,
    purely because the developer's shell exported ``FORCE_COLOR``.

    ⚠️ Do NOT "fix" a failure here by setting ``NO_COLOR=1`` in the gate. Measured against
    ruff 0.11.13: ``NO_COLOR`` does not win against ``FORCE_COLOR``, so that change would
    leave the defect live and this test green. The forcing variable has to be UNSET.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.
    str_var : str
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _complexity_tree(tmp_path)
    cls_result = _run_complexity(tmp_path, dict_extra={str_var: "3"})
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


@pytest.mark.parametrize("str_var", ["FORCE_COLOR", "CLICOLOR_FORCE"])
def test_complexity_gate_reaches_a_verdict_under_forced_colour_exit_code(
    arranged_complexity_gate_reaches_a_verdict_under: tuple, *, str_var: str
) -> None:
    """Complexity gate reaches a verdict under forced colour exit code."""
    cls_result, str_all = arranged_complexity_gate_reaches_a_verdict_under

    assert cls_result.returncode != 0, f"no verdict under {str_var}: {str_all}"


@pytest.mark.parametrize("str_var", ["FORCE_COLOR", "CLICOLOR_FORCE"])
def test_complexity_gate_reaches_a_verdict_under_forced_colour_naming_c901(
    arranged_complexity_gate_reaches_a_verdict_under: tuple, *, str_var: str
) -> None:
    """Complexity gate reaches a verdict under forced colour naming c901."""
    _, str_all = arranged_complexity_gate_reaches_a_verdict_under

    assert "C901" in str_all


@pytest.mark.parametrize("str_var", ["FORCE_COLOR", "CLICOLOR_FORCE"])
def test_complexity_gate_reaches_a_verdict_under_forced_not_naming_syntax_error(
    arranged_complexity_gate_reaches_a_verdict_under: tuple, *, str_var: str
) -> None:
    """Complexity gate reaches a verdict under forced not naming syntax error."""
    _, str_all = arranged_complexity_gate_reaches_a_verdict_under

    assert "syntax error" not in str_all


def test_complexity_gate_passes_a_hatched_tree_under_forced_colour(tmp_path: Path) -> None:
    """The measured symptom was red on a tree that was actually FINE — pin that direction.

    ⚠️ The tree here is *hatched*, not clean, and that is the whole test. A tree with no
    C901 findings cannot catch this bug: ruff prints nothing, the gate parses nothing, and
    no escape ever reaches the arithmetic. The crash needs a finding to read, and the tiers
    that went red all had hatched findings being parsed on their way to being excused.
    """
    _complexity_tree(tmp_path, str_marker="  # complexity-ok: validator, branching IS the work")

    cls_result = _run_complexity(tmp_path, dict_extra={"FORCE_COLOR": "3"})

    assert cls_result.returncode == 0, f"hatched tree red under colour: {cls_result.stderr}"


def test_complexity_finding_carries_no_ansi_escapes(tmp_path: Path) -> None:
    """The printed finding must be plain text a human and a log can both read."""
    _complexity_tree(tmp_path)

    cls_result = _run_complexity(tmp_path, dict_extra={"FORCE_COLOR": "3"})
    str_all = cls_result.stdout + cls_result.stderr
    cls_match = _RE_C901_LINE.search(str_all)

    assert cls_match, f"no C901 line to inspect: {str_all}"
    str_payload = cls_match.group().split("C901")[-1]
    assert not _RE_ANSI.search(str_payload), f"escapes leaked into: {cls_match.group()!r}"


@pytest.fixture
def cls_result_complexity_gate_refuses_to_report_success(tmp_path: Path) -> object:
    """Arrange this case: zero discovered files must FAIL, never read as clean.

    A broken glob otherwise reports success forever — the same blindness the gate exists to
    catch, wearing the gate's own uniform.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    shutil.copy(Path(__file__).resolve().parents[2] / "ruff.toml", tmp_path / "ruff.toml")
    return _run_complexity(tmp_path)


def test_complexity_gate_refuses_to_report_success_on_an_empty_tree_exit_code(
    cls_result_complexity_gate_refuses_to_report_success: object,
) -> None:
    """Complexity gate refuses to report success on an empty tree exit code."""
    cls_result = cls_result_complexity_gate_refuses_to_report_success

    assert cls_result.returncode != 0


def test_complexity_gate_refuses_to_report_checking_refusing_to_report_success(
    cls_result_complexity_gate_refuses_to_report_success: object,
) -> None:
    """Complexity gate refuses to report checking refusing to report success."""
    cls_result = cls_result_complexity_gate_refuses_to_report_success

    assert "refusing to report success" in cls_result.stdout + cls_result.stderr


def test_complexity_hatch_survives_a_formatter_wrapped_signature(tmp_path: Path) -> None:
    """⚠️ The hatch must be found anywhere in the SIGNATURE, not only on the ``def`` line.

    ruff anchors C901 on the ``def``, but ``ruff format`` re-wraps a long signature and pushes
    a trailing comment down onto the closing-paren line. A hatch written correctly therefore
    stopped counting the moment the formatter touched the file — measured on a real function
    in this template, whose reason-carrying hatch silently stopped applying.
    """
    _complexity_tree(tmp_path)
    (tmp_path / "src" / "under_test.py").write_text(
        "def branchy(\n"
        "\ta,\n"
        "\tb,\n"
        ") -> int:  # complexity-ok: validator, branching IS the work\n"
        '\t"""Doc."""\n'
        "\tif a:\n\t\treturn 1\n\tif b:\n\t\treturn 2\n\treturn 3\n",
        encoding="utf-8",
    )

    cls_result = _run_complexity(tmp_path)

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


@pytest.fixture
def cls_result_complexity_hatch_is_not_read_from(tmp_path: Path) -> object:
    """Arrange the case below.

    The scan stops at the end of the signature, so a marker in the body does not excuse.

    Without this bound, widening the search to "the next few lines" would let a comment
    anywhere near the top of a function silence the gate.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    _complexity_tree(tmp_path)
    (tmp_path / "src" / "under_test.py").write_text(
        "def branchy(a, b) -> int:\n"
        '\t"""Doc."""\n'
        "\t# complexity-ok: this is in the BODY and must not count\n"
        "\tif a:\n\t\treturn 1\n\tif b:\n\t\treturn 2\n\treturn 3\n",
        encoding="utf-8",
    )
    return _run_complexity(tmp_path)


def test_complexity_hatch_is_not_read_from_the_function_body_exit_code(
    cls_result_complexity_hatch_is_not_read_from: object,
) -> None:
    """Complexity hatch is not read from the function body exit code."""
    cls_result = cls_result_complexity_hatch_is_not_read_from

    assert cls_result.returncode != 0


def test_complexity_hatch_is_not_read_from_the_function_body_checking_branchy(
    cls_result_complexity_hatch_is_not_read_from: object,
) -> None:
    """Complexity hatch is not read from the function body checking branchy."""
    cls_result = cls_result_complexity_hatch_is_not_read_from

    assert "branchy" in cls_result.stdout + cls_result.stderr


def test_check_urls_stops_scanning_after_a_closing_delimiter(tmp_path: Path) -> None:
    """⚠️ A URL in ORDINARY CODE after a docstring must not be fetched.

    The closing delimiter used to be recognised only at the start of a line, so a docstring
    that closed as ``text \"\"\"`` never flipped the state back — and every later line of the
    module was scanned as if it were still docstring. That is the over-scan direction: it
    fails a gate on a URL that was never in a docstring at all.
    """
    (tmp_path / "module_under_test.py").write_text(
        '"""Summary.\n\n\tProse, and the docstring closes right here."""\n\n'
        f'STR_ENDPOINT = "{_URL_404}"  # ordinary code, never a docstring\n',
        encoding="utf-8",
    )
    _seed_url_cache(tmp_path, str_url=_URL_404, str_status="404")

    cls_result = _run_url_hook(tmp_path)

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def _run_py_gate(str_gate: str, *, path_root: Path) -> subprocess.CompletedProcess:
    """Run a ``bin/*.py`` gate with its cwd set to a prepared tree.

    These gates take no arguments (``pass_filenames: false``) and discover their own targets
    relative to the CWD, so the tree under test is selected by ``cwd``, not by argv.

    Parameters
    ----------
    str_gate : str
        Gate filename, e.g. ``check_provenance.py``.
    path_root : pathlib.Path
        Directory to run the gate in.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run, stdout and stderr captured as text.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [sys.executable, str(_bin_script(str_gate))],
        cwd=path_root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _write(path_file: Path, *, str_text: str) -> Path:
    """Write text to a path, creating parents.

    Parameters
    ----------
    path_file : pathlib.Path
        File to write.
    str_text : str
        Contents.

    Returns
    -------
    pathlib.Path
        The written file.
    """
    path_file.parent.mkdir(parents=True, exist_ok=True)
    path_file.write_text(str_text, encoding="utf-8")
    return path_file


_STR_UNSTAMPED_READ = (
    '"""Loader."""\n\n\ndef load():\n\t"""Load."""\n\treturn read_table("x.csv")\n'
)
_STR_STAMPED_READ = (
    '"""Loader."""\n\n\ndef load():\n\t"""Load."""\n'
    '\treturn stamp_provenance(read_table("x.csv"), url="u")\n'
)


@pytest.fixture
def arranged_provenance_gate_fires_on_a_read(tmp_path: Path) -> tuple:
    """Arrange the case below.

    The should-fail control: a read with no stamp must be reported, by filename.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _write(tmp_path / "src" / "loader.py", str_text=_STR_UNSTAMPED_READ)
    cls_result = _run_py_gate("check_provenance.py", path_root=tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_provenance_gate_fires_on_a_read_without_a_stamp_exit_code(
    arranged_provenance_gate_fires_on_a_read: tuple,
) -> None:
    """Provenance gate fires on a read without a stamp exit code."""
    cls_result, _ = arranged_provenance_gate_fires_on_a_read

    assert cls_result.returncode == 1


def test_provenance_gate_fires_on_a_read_without_a_stamp_naming_loader_py(
    arranged_provenance_gate_fires_on_a_read: tuple,
) -> None:
    """Provenance gate fires on a read without a stamp naming loader py."""
    _, str_all = arranged_provenance_gate_fires_on_a_read

    assert "loader.py" in str_all


def test_provenance_gate_fires_on_a_read_without_a_stamp_naming_stamp_provenance(
    arranged_provenance_gate_fires_on_a_read: tuple,
) -> None:
    """Provenance gate fires on a read without a stamp naming stamp provenance."""
    _, str_all = arranged_provenance_gate_fires_on_a_read

    assert "stamp_provenance" in str_all


@pytest.fixture
def cls_result_provenance_gate_passes_a_stamped_read(tmp_path: Path) -> object:
    """Arrange the case below.

    The positive control — and it must say WHAT it checked, not just stay quiet.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    _write(tmp_path / "src" / "loader.py", str_text=_STR_STAMPED_READ)
    return _run_py_gate("check_provenance.py", path_root=tmp_path)


def test_provenance_gate_passes_a_stamped_read_exit_code(
    cls_result_provenance_gate_passes_a_stamped_read: object,
) -> None:
    """Provenance gate passes a stamped read exit code."""
    cls_result = cls_result_provenance_gate_passes_a_stamped_read

    assert cls_result.returncode == 0


def test_provenance_gate_passes_a_stamped_read_reporting_file_s_checked(
    cls_result_provenance_gate_passes_a_stamped_read: object,
) -> None:
    """Provenance gate passes a stamped read reporting file s checked."""
    cls_result = cls_result_provenance_gate_passes_a_stamped_read

    assert "file(s) checked" in cls_result.stdout


@pytest.fixture
def cls_result_provenance_gate_refuses_to_report_success(tmp_path: Path) -> object:
    """Arrange this case: ⚠️ No ``src/`` is a broken invocation, never a clean project.

    Measured before the fix: with no ``src/`` directory the gate printed **nothing** and
    exited 0 — reporting success for having checked nothing, which is the exact failure it
    exists to catch in someone else's data.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    return _run_py_gate("check_provenance.py", path_root=tmp_path)


def test_provenance_gate_refuses_to_report_success_on_zero_discovery_exit_code(
    cls_result_provenance_gate_refuses_to_report_success: object,
) -> None:
    """Provenance gate refuses to report success on zero discovery exit code."""
    cls_result = cls_result_provenance_gate_refuses_to_report_success

    assert cls_result.returncode == 1


def test_provenance_gate_refuses_to_report_checking_refusing_to_report_success(
    cls_result_provenance_gate_refuses_to_report_success: object,
) -> None:
    """Provenance gate refuses to report checking refusing to report success."""
    cls_result = cls_result_provenance_gate_refuses_to_report_success

    assert "refusing to report success" in cls_result.stdout + cls_result.stderr


_STR_RETURN_TYPE_MISMATCH = (
    '"""M."""\n\n\ndef f() -> int:\n'
    '\t"""Do.\n\n\tReturns\n\t-------\n\tstr\n\t\tA thing.\n\t"""\n\treturn 1\n'
)


@pytest.fixture
def arranged_docstrings_gate_fires_on_a_return(tmp_path: Path) -> tuple:
    """Arrange this case: the should-fail control: the annotation and the docstring must agree.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _write(tmp_path / "src" / "m.py", str_text=_STR_RETURN_TYPE_MISMATCH)
    cls_result = _run_py_gate("check_docstrings.py", path_root=tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_docstrings_gate_fires_on_a_return_type_mismatch_exit_code(
    arranged_docstrings_gate_fires_on_a_return: tuple,
) -> None:
    """Docstrings gate fires on a return type mismatch exit code."""
    cls_result, _ = arranged_docstrings_gate_fires_on_a_return

    assert cls_result.returncode == 1


def test_docstrings_gate_fires_on_a_return_type_mismatch_naming_m_py(
    arranged_docstrings_gate_fires_on_a_return: tuple,
) -> None:
    """Docstrings gate fires on a return type mismatch naming m py."""
    _, str_all = arranged_docstrings_gate_fires_on_a_return

    assert "m.py" in str_all


def test_docstrings_gate_fires_on_a_return_type_mismatch_naming_return_type_mismatch(
    arranged_docstrings_gate_fires_on_a_return: tuple,
) -> None:
    """Docstrings gate fires on a return type mismatch naming return type mismatch."""
    _, str_all = arranged_docstrings_gate_fires_on_a_return

    assert "Return type mismatch" in str_all


_STR_KWONLY_PARAM_TYPE_MISMATCH = (
    '"""M."""\n\n\ndef f(*, n: int) -> None:\n'
    '\t"""Do.\n\n\tParameters\n\t----------\n\tn : str\n\t\tA thing.\n\t"""\n'
)


@pytest.fixture
def arranged_docstrings_gate_fires_on_a_keyword(tmp_path: Path) -> tuple:
    """Arrange the case below.

    The should-fail control: a keyword-only parameter is checked like any other.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _write(tmp_path / "src" / "m.py", str_text=_STR_KWONLY_PARAM_TYPE_MISMATCH)
    cls_result = _run_py_gate("check_docstrings.py", path_root=tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_docstrings_gate_fires_on_a_keyword_only_param_type_mismatch_exit_code(
    arranged_docstrings_gate_fires_on_a_keyword: tuple,
) -> None:
    """Docstrings gate fires on a keyword only param type mismatch exit code."""
    cls_result, _ = arranged_docstrings_gate_fires_on_a_keyword

    assert cls_result.returncode == 1


def test_docstrings_gate_fires_on_a_keyword_only_param_type_mismatch_naming_m_py(
    arranged_docstrings_gate_fires_on_a_keyword: tuple,
) -> None:
    """Docstrings gate fires on a keyword only param type mismatch naming m py."""
    _, str_all = arranged_docstrings_gate_fires_on_a_keyword

    assert "m.py" in str_all


def test_docstrings_gate_fires_on_a_keyword_only_naming_parameter_type_mismatch_in_f(
    arranged_docstrings_gate_fires_on_a_keyword: tuple,
) -> None:
    """Docstrings gate fires on a keyword only naming parameter type mismatch in f."""
    _, str_all = arranged_docstrings_gate_fires_on_a_keyword

    assert "Parameter type mismatch in f(n)" in str_all


@pytest.fixture
def cls_result_docstrings_gate_refuses_to_report_success(tmp_path: Path) -> object:
    """Arrange this case: ⚠️ No ``src/`` means a wrong cwd or a renamed layout, not a clean tree.

    Same measured defect as check_provenance: silent exit 0 over an empty glob.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    return _run_py_gate("check_docstrings.py", path_root=tmp_path)


def test_docstrings_gate_refuses_to_report_success_on_zero_discovery_exit_code(
    cls_result_docstrings_gate_refuses_to_report_success: object,
) -> None:
    """Docstrings gate refuses to report success on zero discovery exit code."""
    cls_result = cls_result_docstrings_gate_refuses_to_report_success

    assert cls_result.returncode == 1


def test_docstrings_gate_refuses_to_report_checking_refusing_to_report_success(
    cls_result_docstrings_gate_refuses_to_report_success: object,
) -> None:
    """Docstrings gate refuses to report checking refusing to report success."""
    cls_result = cls_result_docstrings_gate_refuses_to_report_success

    assert "refusing to report success" in cls_result.stdout + cls_result.stderr


@pytest.fixture
def arranged_docs_sections_gate_fires_on_a(tmp_path: Path) -> tuple:
    """Arrange the case below.

    The should-fail control: a nav that omits the canonical pages must be reported.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _write(tmp_path / "mkdocs.yml", str_text="site_name: X\nnav:\n  - Home: index.md\n")
    cls_result = _run_py_gate("check_docs_sections.py", path_root=tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_docs_sections_gate_fires_on_a_missing_canonical_page_exit_code(
    arranged_docs_sections_gate_fires_on_a: tuple,
) -> None:
    """Docs sections gate fires on a missing canonical page exit code."""
    cls_result, _ = arranged_docs_sections_gate_fires_on_a

    assert cls_result.returncode == 1


def test_docs_sections_gate_fires_on_a_missing_canonical_page_naming_usage_md(
    arranged_docs_sections_gate_fires_on_a: tuple,
) -> None:
    """Docs sections gate fires on a missing canonical page naming usage md."""
    _, str_all = arranged_docs_sections_gate_fires_on_a

    assert "usage.md" in str_all


@pytest.fixture
def cls_result_docs_sections_gate_announces_its_skip(tmp_path: Path) -> object:
    """Arrange this case: no ``mkdocs.yml`` is a legitimate skip — but it must SAY so.

    This is the property that separates an acceptable skip from the two defects above: a
    project may genuinely ship no docs site, so exit 0 is right, and the printed sentence is
    what stops that zero from being mistaken for "the docs skeleton is intact".

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    return _run_py_gate("check_docs_sections.py", path_root=tmp_path)


def test_docs_sections_gate_announces_its_skip_rather_than_passing_exit_code(
    cls_result_docs_sections_gate_announces_its_skip: object,
) -> None:
    """Docs sections gate announces its skip rather than passing exit code."""
    cls_result = cls_result_docs_sections_gate_announces_its_skip

    assert cls_result.returncode == 0


def test_docs_sections_gate_announces_its_skip_rather_than_reporting_skipping(
    cls_result_docs_sections_gate_announces_its_skip: object,
) -> None:
    """Docs sections gate announces its skip rather than reporting skipping."""
    cls_result = cls_result_docs_sections_gate_announces_its_skip

    assert "skipping" in cls_result.stdout


def _run_docs_code_refs_gate(path_root: Path) -> subprocess.CompletedProcess:
    """Run ``check_docs_code_refs.py --root <path_root>``.

    Parameters
    ----------
    path_root : pathlib.Path
        The throwaway project tree to check.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run, stdout and stderr captured as text.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [sys.executable, str(_bin_script("check_docs_code_refs.py")), "--root", str(path_root)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _seed_widgets_module(tmp_path: Path) -> None:
    """Write a minimal ``src/chassis/widgets.py`` defining exactly ``build_widget``.

    Parameters
    ----------
    tmp_path : pathlib.Path
        The throwaway project tree.

    Returns
    -------
    None
    """
    _write(tmp_path / "src" / "chassis" / "__init__.py", str_text="")
    _write(
        tmp_path / "src" / "chassis" / "widgets.py",
        str_text=(
            '"""Widgets."""\n\n\ndef build_widget() -> str:\n\t"""Build one."""\n\treturn "w"\n'
        ),
    )


@pytest.fixture
def arranged_docs_code_refs_gate_fires_on(tmp_path: Path) -> tuple:
    """Arrange the case below.

    The should-fail control: a real module cited for a symbol it never defines.

    This is the renamed-export case the module docstring describes — the module still exists
    (so a `ModuleNotFoundError` alone would miss it), but the docs cite a name that isn't there.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    _seed_widgets_module(tmp_path)
    _write(
        tmp_path / "docs" / "bad.md",
        str_text="# Bad\n\n```python\nfrom chassis.widgets import build_gadget\n```\n",
    )
    cls_result = _run_docs_code_refs_gate(tmp_path)
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_docs_code_refs_gate_fires_on_a_symbol_that_does_not_exist_exit_code(
    arranged_docs_code_refs_gate_fires_on: tuple,
) -> None:
    """Docs code refs gate fires on a symbol that does not exist exit code."""
    cls_result, _ = arranged_docs_code_refs_gate_fires_on

    assert cls_result.returncode == 1


def test_docs_code_refs_gate_fires_on_a_symbol_that_does_not_naming_docs_bad_md_4(
    arranged_docs_code_refs_gate_fires_on: tuple,
) -> None:
    """Docs code refs gate fires on a symbol that does not naming docs bad md 4."""
    _, str_all = arranged_docs_code_refs_gate_fires_on

    assert "docs/bad.md:4" in str_all


def test_docs_code_refs_gate_fires_on_a_symbol_that_does_not_naming_build_gadget(
    arranged_docs_code_refs_gate_fires_on: tuple,
) -> None:
    """Docs code refs gate fires on a symbol that does not naming build gadget."""
    _, str_all = arranged_docs_code_refs_gate_fires_on

    assert "build_gadget" in str_all


def test_docs_code_refs_gate_fires_on_a_symbol_that_does_not_naming_chassis_widgets(
    arranged_docs_code_refs_gate_fires_on: tuple,
) -> None:
    """Docs code refs gate fires on a symbol that does not naming chassis widgets."""
    _, str_all = arranged_docs_code_refs_gate_fires_on

    assert "chassis.widgets" in str_all


def test_docs_code_refs_gate_passes_on_the_real_symbol(tmp_path: Path) -> None:
    """The should-pass control: the same page, citing the symbol that actually exists."""
    _seed_widgets_module(tmp_path)
    _write(
        tmp_path / "docs" / "good.md",
        str_text="# Good\n\n```python\nfrom chassis.widgets import build_widget\n```\n",
    )

    cls_result = _run_docs_code_refs_gate(tmp_path)

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def test_docs_code_refs_gate_respects_the_escape_hatch(tmp_path: Path) -> None:
    """``<!-- docs-refs-ok: <reason> -->`` immediately before the fence exempts the block."""
    _seed_widgets_module(tmp_path)
    _write(
        tmp_path / "docs" / "before.md",
        str_text="# Before example\n\n"
        "<!-- docs-refs-ok: deliberately-wrong sample, see architecture.md -->\n"
        "```python\nfrom chassis.widgets import build_gadget\n```\n",
    )

    cls_result = _run_docs_code_refs_gate(tmp_path)

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


@pytest.fixture
def cls_result_docs_code_refs_gate_treats_zero(tmp_path: Path) -> object:
    """Arrange the case below.

    No ``src/`` (or a docs page citing only stdlib) is a normal state — but it must SAY so.

    Measured against `templates/lib-minimal`'s own shipped docs, which carry zero fenced
    ```python blocks at all: forcing a non-zero floor here would fail a project for a reason
    unrelated to any defect, the same "gate nobody can pay" trap the `bin/` complexity ceiling
    already documents. The printed count is what stops that zero from reading as unchecked.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    _write(
        tmp_path / "docs" / "stdlib_only.md",
        str_text="# Stdlib\n\n```python\nfrom dataclasses import dataclass\n```\n",
    )
    return _run_docs_code_refs_gate(tmp_path)


def test_docs_code_refs_gate_treats_zero_in_scope_candidates_exit_code(
    cls_result_docs_code_refs_gate_treats_zero: object,
) -> None:
    """Docs code refs gate treats zero in scope candidates exit code."""
    cls_result = cls_result_docs_code_refs_gate_treats_zero

    assert cls_result.returncode == 0


def test_docs_code_refs_gate_treats_zero_in_scope_reporting_0_first_party_candidate(
    cls_result_docs_code_refs_gate_treats_zero: object,
) -> None:
    """Docs code refs gate treats zero in scope reporting 0 first party candidate."""
    cls_result = cls_result_docs_code_refs_gate_treats_zero

    assert "0 first-party candidate" in cls_result.stdout


def _materialise_gate_tree(path_root: Path, *, str_script: str) -> Path:
    """Copy ``bin/lib`` plus one wrapper into a throwaway project tree.

    ⚠️ Required rather than merely tidy. These wrappers open ``main()`` with
    ``cd "$SCRIPT_DIR/.."``, so they audit the tree that contains the SCRIPT and ignore the
    caller's cwd entirely. Running the repo's own copy against a ``cwd=tmp_path`` therefore
    silently audits ``templates/python-common`` — measured while writing these tests, where a
    one-workflow fixture reported ``7 workflow(s)``. The script has to live in the tree.

    Parameters
    ----------
    path_root : pathlib.Path
        Project root to build.
    str_script : str
        Wrapper filename, e.g. ``lint_actions.sh``.

    Returns
    -------
    pathlib.Path
        Path to the copied script inside the throwaway tree.
    """
    path_bin = path_root / "bin"
    path_bin.mkdir(parents=True, exist_ok=True)
    _materialise_bin_lib(path_bin)
    path_script = path_bin / str_script
    shutil.copy(_bin_script(str_script), path_script)
    return path_script


def _shadow(path_dir: Path, *, str_tool: str) -> Path:
    """Place a stub named ``str_tool`` in ``path_dir`` that fails every invocation.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory that will go first on ``PATH``.
    str_tool : str
        Executable name to shadow.

    Returns
    -------
    pathlib.Path
        ``path_dir``, so calls chain in a caller without a loop.
    """
    path_dir.mkdir(parents=True, exist_ok=True)
    path_stub = path_dir / str_tool
    path_stub.write_text("#!/bin/sh\nexit 127\n", encoding="utf-8")
    path_stub.chmod(0o755)
    return path_dir


def _stub_ok(path_dir: Path, *, str_tool: str) -> Path:
    """Place a stub named ``str_tool`` in ``path_dir`` that succeeds at everything.

    The counterpart to ``_shadow``: it makes a tool resolve as PRESENT and healthy, so a test
    can reach a branch that lies *past* resolution — discovery, for instance — without needing
    the real tool installed.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory that will go first on ``PATH``.
    str_tool : str
        Executable name to provide.

    Returns
    -------
    pathlib.Path
        ``path_dir``, so calls chain in a caller without a loop.
    """
    path_dir.mkdir(parents=True, exist_ok=True)
    path_stub = path_dir / str_tool
    path_stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path_stub.chmod(0o755)
    return path_dir


def _path_with(path_dir: Path) -> str:
    """Return a ``PATH`` value with ``path_dir`` first.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory to prepend.

    Returns
    -------
    str
        The composed PATH.
    """
    return f"{path_dir}{os.pathsep}{os.environ.get('PATH', '')}"


def _shadow_tool_and_poetry(path_root: Path, *, str_tool: str) -> str:
    """Build a ``PATH`` on which ``str_tool`` is unresolvable by EITHER branch.

    ⚠️ Shadowing the tool alone is not enough, and CI is where that shows. These wrappers
    resolve a vendored copy first (``run_poetry run <tool> --version``) and only then look on
    ``PATH``; on a developer box neither exists so a tool-only stub looks sufficient, while in
    CI the vendored copy resolves, the gate really runs, and a test asserting the missing-tool
    contract fails for the opposite of the reason it was written.

    Stubbing ``poetry`` closes the first branch because ``resolve_poetry`` accepts it on a bare
    ``command -v`` and the following ``run_poetry run … --version`` then fails — so both
    branches report absent, on any machine.

    Parameters
    ----------
    path_root : pathlib.Path
        Directory to create the stub directory under.
    str_tool : str
        The gate's tool, e.g. ``actionlint``.

    Returns
    -------
    str
        A PATH value with the stub directory first.
    """
    path_stub_dir = path_root / "_stubbin"
    _shadow(path_stub_dir, str_tool=str_tool)
    _shadow(path_stub_dir, str_tool="poetry")
    return _path_with(path_stub_dir)


def _shadow_hadolint_completely(path_root: Path) -> str:
    """Build a ``PATH`` on which lint_docker.sh can resolve NO hadolint at all.

    ⚠️ Three names, because this wrapper has three ways to find the tool: a vendored copy via
    poetry, a system ``hadolint``, and — deliberately — the official image run through
    ``docker``. GitHub runners have Docker, so stubbing only ``hadolint`` leaves the image
    branch live and the gate really lints, which is the opposite of the contract under test.

    Parameters
    ----------
    path_root : pathlib.Path
        Directory to create the stub directory under.

    Returns
    -------
    str
        A PATH value with the stub directory first.
    """
    path_stub_dir = path_root / "_stubbin"
    _shadow(path_stub_dir, str_tool="hadolint")
    _shadow(path_stub_dir, str_tool="docker")
    _shadow(path_stub_dir, str_tool="poetry")
    return _path_with(path_stub_dir)


def _run_sh_gate(
    path_script: Path, *, dict_extra: Mapping[str, str] = _MAPPING_NO_EXTRA_ENV
) -> subprocess.CompletedProcess:
    """Run a wrapper from inside its materialised tree.

    Parameters
    ----------
    path_script : pathlib.Path
        The copied script, as returned by ``_materialise_gate_tree``.
    dict_extra : Mapping[str, str]
        Environment entries layered over the inherited environment.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    dict_env = dict(os.environ)
    dict_env.update(dict_extra)
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script)],
        capture_output=True,
        encoding="utf-8",
        check=False,
        env=dict_env,
    )


_STR_VALID_WORKFLOW = (
    "name: x\non: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n"
    "    timeout-minutes: 5\n    steps:\n      - run: echo hi\n"
)


@pytest.fixture
def arranged_lint_actions_required_flag_makes_the(tmp_path: Path) -> tuple:
    """Arrange the case below.

    ⚠️ The witness for the missing-tool branch: in CI a skip is not an acceptable green.

    A graceful skip is right on a contributor's box and placebo in CI, which is why
    ``LINT_ACTIONS_REQUIRED=1`` exists. Without a test, that flag is a claim nobody checked.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_actions.sh")
    _write(tmp_path / ".github" / "workflows" / "w.yaml", str_text=_STR_VALID_WORKFLOW)
    cls_result = _run_sh_gate(
        path_script,
        dict_extra={
            "PATH": _shadow_tool_and_poetry(tmp_path, str_tool="actionlint"),
            "LINT_ACTIONS_REQUIRED": "1",
        },
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_lint_actions_required_flag_makes_the_skip_impossible_exit_code(
    arranged_lint_actions_required_flag_makes_the: tuple,
) -> None:
    """Lint actions required flag makes the skip impossible exit code."""
    cls_result, _ = arranged_lint_actions_required_flag_makes_the

    assert cls_result.returncode != 0


def test_lint_actions_required_flag_makes_the_skip_impossible_naming_required(
    arranged_lint_actions_required_flag_makes_the: tuple,
) -> None:
    """Lint actions required flag makes the skip impossible naming required."""
    _, str_all = arranged_lint_actions_required_flag_makes_the

    assert "required" in str_all


@pytest.fixture
def cls_result_lint_actions_skips_gracefully_when_not(tmp_path: Path) -> object:
    """Arrange the case below.

    The same absent tool without the flag is a warning and a zero — the local contract.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_actions.sh")
    _write(tmp_path / ".github" / "workflows" / "w.yaml", str_text=_STR_VALID_WORKFLOW)
    return _run_sh_gate(
        path_script, dict_extra={"PATH": _shadow_tool_and_poetry(tmp_path, str_tool="actionlint")}
    )


def test_lint_actions_skips_gracefully_when_not_required_exit_code(
    cls_result_lint_actions_skips_gracefully_when_not: object,
) -> None:
    """Lint actions skips gracefully when not required exit code."""
    cls_result = cls_result_lint_actions_skips_gracefully_when_not

    assert cls_result.returncode == 0


def test_lint_actions_skips_gracefully_when_not_required_checking_skip(
    cls_result_lint_actions_skips_gracefully_when_not: object,
) -> None:
    """Lint actions skips gracefully when not required checking skip."""
    cls_result = cls_result_lint_actions_skips_gracefully_when_not

    assert "skip" in cls_result.stdout + cls_result.stderr


@pytest.fixture
def arranged_lint_actions_a_broken_binary_on(tmp_path: Path) -> tuple:
    """Arrange the case below.

    ⚠️ `command -v` answers "is there a file by that name", never "does it run".

    Measured (blueprintx#111): a stub named ``actionlint`` that exits 127 satisfied the bare
    ``command -v`` probe, so the wrapper announced ``actionlint [system]: 7 workflow(s)`` and
    then propagated the stub's 127 — blaming the workflows for the tool's failure to start.
    The poetry branch always probed ``--version``; the system branch did not, though the
    function's own comment claimed both did.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_actions.sh")
    _write(tmp_path / ".github" / "workflows" / "w.yaml", str_text=_STR_VALID_WORKFLOW)
    cls_result = _run_sh_gate(
        path_script, dict_extra={"PATH": _shadow_tool_and_poetry(tmp_path, str_tool="actionlint")}
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_lint_actions_a_broken_binary_on_path_resolves_as_absent_exit_code(
    arranged_lint_actions_a_broken_binary_on: tuple,
) -> None:
    """Lint actions a broken binary on path resolves as absent exit code."""
    cls_result, str_all = arranged_lint_actions_a_broken_binary_on

    assert cls_result.returncode == 0, f"the stub's exit leaked out: {str_all}"


def test_lint_actions_a_broken_binary_on_path_resolves_as_absent_not_naming_127(
    arranged_lint_actions_a_broken_binary_on: tuple,
) -> None:
    """Lint actions a broken binary on path resolves as absent not naming 127."""
    _, str_all = arranged_lint_actions_a_broken_binary_on

    assert "127" not in str_all


def test_lint_actions_a_broken_binary_on_path_resolves_as_absent_not_naming_system(
    arranged_lint_actions_a_broken_binary_on: tuple,
) -> None:
    """Lint actions a broken binary on path resolves as absent not naming system."""
    _, str_all = arranged_lint_actions_a_broken_binary_on

    assert "[system]" not in str_all


@pytest.fixture
def arranged_lint_actions_fails_when_discovery_matches(tmp_path: Path) -> tuple:
    """Arrange the case below.

    ⚠️ The witness for the zero-discovery branch: actionlint exits 0 with no arguments.

    So a wrapper whose glob matched nothing reports success forever — green precisely because
    it is checking nothing. The count must be asserted, not the exit code. The required flag
    is set so the run reaches discovery instead of stopping at the absent tool.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_actions.sh")
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    path_stub_dir = tmp_path / "_stubbin"
    _stub_ok(path_stub_dir, str_tool="actionlint")
    _shadow(path_stub_dir, str_tool="poetry")
    cls_result = _run_sh_gate(
        path_script, dict_extra={"PATH": _path_with(path_stub_dir), "LINT_ACTIONS_REQUIRED": "1"}
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_lint_actions_fails_when_discovery_matches_zero_files_exit_code(
    arranged_lint_actions_fails_when_discovery_matches: tuple,
) -> None:
    """Lint actions fails when discovery matches zero files exit code."""
    cls_result, _ = arranged_lint_actions_fails_when_discovery_matches

    assert cls_result.returncode != 0


def test_lint_actions_fails_when_discovery_matches_zero_files_naming_vacuously(
    arranged_lint_actions_fails_when_discovery_matches: tuple,
) -> None:
    """Lint actions fails when discovery matches zero files naming vacuously."""
    _, str_all = arranged_lint_actions_fails_when_discovery_matches

    assert "vacuously" in str_all


@pytest.fixture
def cls_result_lint_sql_skips_when_no_sql(tmp_path: Path) -> object:
    """Arrange the case below.

    A tier with no ``.sql`` is a legitimate skip, and the wrapper must announce it.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_sql.sh")
    return _run_sh_gate(path_script)


def test_lint_sql_skips_when_no_sql_files_exist_exit_code(
    cls_result_lint_sql_skips_when_no_sql: object,
) -> None:
    """Lint sql skips when no sql files exist exit code."""
    cls_result = cls_result_lint_sql_skips_when_no_sql

    assert cls_result.returncode == 0


def test_lint_sql_skips_when_no_sql_files_exist_checking_skip(
    cls_result_lint_sql_skips_when_no_sql: object,
) -> None:
    """Lint sql skips when no sql files exist checking skip."""
    cls_result = cls_result_lint_sql_skips_when_no_sql

    assert "skip" in (cls_result.stdout + cls_result.stderr).lower()


def test_lint_yaml_reports_which_branch_it_took(tmp_path: Path) -> None:
    """The wrapper must never exit 0 in silence — a silent gate reads as an absent one."""
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_yaml.sh")
    _write(tmp_path / "conf.yaml", str_text="a: 1\n")

    cls_result = _run_sh_gate(path_script)

    assert (cls_result.stdout + cls_result.stderr).strip(), "exited without saying anything"


@pytest.fixture
def arranged_unix_filenames_gate_fires_on_a(tmp_path: Path) -> tuple:
    """Arrange the case below.

    The should-fail control for the argv path — the one pre-commit actually uses.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_bad = _write(tmp_path / "bad name.py", str_text="x = 1\n")
    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(_bin_script("check_unix_filenames.sh")), path_bad.name],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_unix_filenames_gate_fires_on_a_filename_with_a_space_exit_code(
    arranged_unix_filenames_gate_fires_on_a: tuple,
) -> None:
    """Unix filenames gate fires on a filename with a space exit code."""
    cls_result, _ = arranged_unix_filenames_gate_fires_on_a

    assert cls_result.returncode != 0


def test_unix_filenames_gate_fires_on_a_filename_with_a_space_naming_bad_name_py(
    arranged_unix_filenames_gate_fires_on_a: tuple,
) -> None:
    """Unix filenames gate fires on a filename with a space naming bad name py."""
    _, str_all = arranged_unix_filenames_gate_fires_on_a

    assert "bad name.py" in str_all


def test_unix_filenames_gate_accepts_a_conventional_filename(tmp_path: Path) -> None:
    """The positive control, so the test above is proving the rule and not a crash."""
    path_ok = _write(tmp_path / "good_name.py", str_text="x = 1\n")

    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(_bin_script("check_unix_filenames.sh")), path_ok.name],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )

    assert cls_result.returncode == 0


def test_no_bin_script_names_the_deleted_stale_run_rerunner() -> None:
    """Nothing under ``bin/`` points at ``rerun_stale_gate_runs.sh`` any more.

    The review gate posts its verdict as a head-attached check-run (blueprintx#1280), so there
    are no stale failed runs to re-run; the script was deleted in blueprintx#1337.
    """
    path_bin = _bin_script("check_unix_filenames.sh").parent
    str_name = "rerun_stale_gate_runs"

    assert not (path_bin / f"{str_name}.sh").exists()
    list_hits = [
        path.name
        for path in path_bin.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and str_name in path.read_text(encoding="utf-8", errors="ignore")
    ]
    assert list_hits == []


_BOOL_DEPTRY = importlib.util.find_spec("deptry") is not None

_STR_EMPTY_MANIFEST = '[project]\nname = "probe"\nversion = "0.0.0"\ndependencies = []\n'

_STR_UNDECLARED_IMPORT = "import pandas\n\n\ndef go() -> None:\n\tprint(pandas)\n"


def _poetry_forwarding_deptry(path_dir: Path) -> str:
    """Return a ``PATH`` whose ``poetry`` forwards ``poetry run deptry …`` to this interpreter.

    ⚠️ A stub is the only way to exercise this wrapper end-to-end. ``lint_deps.sh`` reaches
    deptry exclusively through ``poetry run`` — by design, since outside the venv deptry
    inverts its verdict — and a throwaway ``tmp_path`` tree has no Poetry environment to run.
    Forwarding to ``sys.executable`` runs the REAL deptry in the REAL venv, so what is stubbed
    is the launcher, never the tool whose behaviour is being asserted.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory to create the stub in; it is prepended to PATH.

    Returns
    -------
    str
        A PATH value with the stub directory first.
    """
    path_dir.mkdir(parents=True, exist_ok=True)
    path_stub = path_dir / "poetry"
    path_stub.write_text(
        f'#!/bin/sh\n[ "$1" = run ] || exit 1\nshift 2\nexec "{sys.executable}" -m deptry "$@"\n',
        encoding="utf-8",
    )
    path_stub.chmod(0o755)
    return _path_with(path_dir)


@pytest.fixture
def arranged_deps_gate_fires_on_an_import(tmp_path: Path) -> tuple:
    """Arrange this case: ⚠️ The witness the whole gate exists for, and it is not hypothetical.

    The rule ("every imported package is a direct dependency") was prose with no enforcement
    until blueprintx#238, and the gate's first run found both DDD tiers importing pandas in
    five ``src/utils`` modules while declaring it nowhere — it arrived only through
    ``purecalendars``, a business-day calendar. This test reproduces that exact shape: a
    package that IS installed, IS imported, and is NOT declared. Without it, the gate's
    central claim rests on the day somebody happened to run it.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_deps.sh")
    _write(tmp_path / "pyproject.toml", str_text=_STR_EMPTY_MANIFEST)
    _write(tmp_path / "src" / "probe.py", str_text=_STR_UNDECLARED_IMPORT)
    cls_result = _run_sh_gate(
        path_script, dict_extra={"PATH": _poetry_forwarding_deptry(tmp_path / "_stub")}
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


@pytest.mark.skipif(not _BOOL_DEPTRY, reason="deptry is not installed in this environment")
def test_deps_gate_fires_on_an_import_that_is_no_declared_dependency_exit_code(
    arranged_deps_gate_fires_on_an_import: tuple,
) -> None:
    """Deps gate fires on an import that is no declared dependency exit code."""
    cls_result, str_all = arranged_deps_gate_fires_on_an_import

    assert cls_result.returncode != 0, f"the undeclared import passed the gate: {str_all}"


@pytest.mark.skipif(not _BOOL_DEPTRY, reason="deptry is not installed in this environment")
def test_deps_gate_fires_on_an_import_that_is_no_declared_dependency_naming_pandas(
    arranged_deps_gate_fires_on_an_import: tuple,
) -> None:
    """Deps gate fires on an import that is no declared dependency naming pandas."""
    _, str_all = arranged_deps_gate_fires_on_an_import

    assert "pandas" in str_all, f"the gate failed without naming the offender: {str_all}"


@pytest.mark.skipif(not _BOOL_DEPTRY, reason="deptry is not installed in this environment")
def test_deps_gate_passes_when_the_same_import_is_declared(tmp_path: Path) -> None:
    """The other half of the pair: the gate must be quiet once the rule is satisfied.

    A gate tested only on its failing case can be a function that always fails, and nothing in
    a red run distinguishes the two. Declaring the import is the ONLY change from the test
    above.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_deps.sh")
    _write(
        tmp_path / "pyproject.toml",
        str_text=_STR_EMPTY_MANIFEST.replace("dependencies = []", 'dependencies = ["pandas"]'),
    )
    _write(tmp_path / "src" / "probe.py", str_text=_STR_UNDECLARED_IMPORT)

    cls_result = _run_sh_gate(
        path_script, dict_extra={"PATH": _poetry_forwarding_deptry(tmp_path / "_stub")}
    )
    str_all = cls_result.stdout + cls_result.stderr

    assert cls_result.returncode == 0, f"a declared dependency was reported anyway: {str_all}"


@pytest.fixture
def arranged_deps_gate_fails_when_discovery_matches(tmp_path: Path) -> tuple:
    """Arrange the case below.

    ⚠️ The witness for the zero-discovery branch: deptry exits 0 when it scans nothing.

    So a gate whose target directory was renamed reports success forever — green precisely
    because it is checking nothing. This is the same vacuous-success shape ``lint_actions.sh``
    and ``check_complexity.sh`` each carry a guard for, and the reason the wrapper asserts the
    file count instead of trusting the exit code.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_deps.sh")
    _write(tmp_path / "pyproject.toml", str_text=_STR_EMPTY_MANIFEST)
    (tmp_path / "src").mkdir(parents=True, exist_ok=True)
    cls_result = _run_sh_gate(
        path_script, dict_extra={"PATH": _poetry_forwarding_deptry(tmp_path / "_stub")}
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_deps_gate_fails_when_discovery_matches_zero_python_files_exit_code(
    arranged_deps_gate_fails_when_discovery_matches: tuple,
) -> None:
    """Deps gate fails when discovery matches zero python files exit code."""
    cls_result, str_all = arranged_deps_gate_fails_when_discovery_matches

    assert cls_result.returncode != 0, f"an empty tree reported success: {str_all}"


def test_deps_gate_fails_when_discovery_matches_zero_naming_no_python_files_found(
    arranged_deps_gate_fails_when_discovery_matches: tuple,
) -> None:
    """Deps gate fails when discovery matches zero naming no python files found."""
    _, str_all = arranged_deps_gate_fails_when_discovery_matches

    assert "No Python files found" in str_all


@pytest.fixture
def arranged_deps_gate_hard_fails_when_deptry(tmp_path: Path) -> tuple:
    """Arrange the case below.

    ⚠️ Unlike its sibling wrappers, this gate must NOT skip gracefully when the tool is gone.

    ``lint_shell.sh`` / ``lint_actions.sh`` skip on a constrained box because their tools are
    system binaries whose answer does not depend on the caller. deptry's does: it resolves a
    module to a distribution through the metadata of the environment it runs in, so a PATH copy
    outside the venv answers a different question. Measured on ddd-service-native-db, an
    outside-venv run produced 9 findings, all false and two mutually contradictory
    ('python-dotenv' declared-but-unused AND 'dotenv' missing), while both genuine defects
    disappeared. A confident wrong answer in both directions is worse than no gate, which is
    why absence is fatal here — and why that asymmetry needs a test of its own.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_gate_tree(tmp_path, str_script="lint_deps.sh")
    _write(tmp_path / "pyproject.toml", str_text=_STR_EMPTY_MANIFEST)
    _write(tmp_path / "src" / "probe.py", str_text=_STR_UNDECLARED_IMPORT)
    cls_result = _run_sh_gate(
        path_script, dict_extra={"PATH": _shadow_tool_and_poetry(tmp_path, str_tool="deptry")}
    )
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


def test_deps_gate_hard_fails_when_deptry_is_unresolvable_instead_exit_code(
    arranged_deps_gate_hard_fails_when_deptry: tuple,
) -> None:
    """Deps gate hard fails when deptry is unresolvable instead exit code."""
    cls_result, str_all = arranged_deps_gate_hard_fails_when_deptry

    assert cls_result.returncode != 0, f"an absent gate reported success: {str_all}"


def test_deps_gate_hard_fails_when_deptry_is_unresolvable_naming_not_resolvable(
    arranged_deps_gate_hard_fails_when_deptry: tuple,
) -> None:
    """Deps gate hard fails when deptry is unresolvable naming not resolvable."""
    _, str_all = arranged_deps_gate_hard_fails_when_deptry

    assert "not resolvable" in str_all


def test_deps_gate_hard_fails_when_deptry_is_unresolvable_instead_not_naming_skip(
    arranged_deps_gate_hard_fails_when_deptry: tuple,
) -> None:
    """Deps gate hard fails when deptry is unresolvable instead not naming skip."""
    _, str_all = arranged_deps_gate_hard_fails_when_deptry

    assert "skip" not in str_all.lower()


def _run_template_drift(list_args: list[str]) -> subprocess.CompletedProcess:
    """Run ``check_template_drift.py`` with explicit CLI args.

    Unlike the cwd-discovering gates above, this script takes ``--root``/``--blueprintx-root``
    explicitly, so the runner passes argv through rather than relying on ``cwd``.

    Parameters
    ----------
    list_args : list of str
        CLI arguments, e.g. ``["--root", str(path), "--blueprintx-root", str(path)]``.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run, stdout and stderr captured as text.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [sys.executable, str(_bin_script("check_template_drift.py")), *list_args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _seed_fake_blueprintx_checkout(path_root: Path) -> None:
    """Materialise a minimal fake BlueprintX checkout the drift script can parse.

    Only what ``required_relpaths`` reads: a stand-in for the shared scaffold lib that speaks
    its ``--list-copies`` contract (one file copy plus one wholesale directory copy), and the
    two source paths it names.

    Parameters
    ----------
    path_root : pathlib.Path
        Root of the fake checkout.

    Returns
    -------
    None
    """
    _write(
        path_root / "bin" / "lib" / "scaffold_python_templates.sh",
        str_text='[ "$1" = --list-copies ] || exit 1\n'
        "printf 'COPY\\tfile\\ttemplates/python-common/.codespellrc\\t.codespellrc\\n'\n"
        "printf 'COPY\\tdir\\ttemplates/python-common/bin\\tbin\\n'\n",
    )
    _write(
        path_root / "templates" / "python-common" / ".codespellrc",
        str_text="ignore-words-list =\n",
    )
    _write(
        path_root / "templates" / "python-common" / "bin" / "check_complexity.sh",
        str_text="#!/bin/bash\n",
    )


@pytest.fixture
def cls_result_template_drift_skips_loudly_with_no(tmp_path: Path) -> object:
    """Arrange the case below.

    ⚠️ No stamp must SKIP loudly, never silently pass as if compared and clean.

    This is the path BlueprintX's own tree always takes when the gate runs over itself
    (``--root .``) — it has no tier, so the self-skip must say so out loud rather than print
    an all-clear for a comparison that never happened.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    path_project = tmp_path / "project"
    path_project.mkdir()
    return _run_template_drift(["--root", str(path_project)])


def test_template_drift_skips_loudly_with_no_provenance_stamp_exit_code(
    cls_result_template_drift_skips_loudly_with_no: object,
) -> None:
    """Template drift skips loudly with no provenance stamp exit code."""
    cls_result = cls_result_template_drift_skips_loudly_with_no

    assert cls_result.returncode == 0


def test_template_drift_skips_loudly_with_no_provenance_stamp_reporting_skipped(
    cls_result_template_drift_skips_loudly_with_no: object,
) -> None:
    """Template drift skips loudly with no provenance stamp reporting skipped."""
    cls_result = cls_result_template_drift_skips_loudly_with_no

    assert "SKIPPED" in cls_result.stdout


def test_template_drift_skips_loudly_with_not_reporting_no_template_drift_detected(
    cls_result_template_drift_skips_loudly_with_no: object,
) -> None:
    """Template drift skips loudly with not reporting no template drift detected."""
    cls_result = cls_result_template_drift_skips_loudly_with_no

    assert "no template drift detected" not in cls_result.stdout.lower()


@pytest.fixture
def cls_result_template_drift_reports_a_file_the(tmp_path: Path) -> object:
    """Arrange the case below.

    The should-fail witness: a file the template ships but the project lacks is named.

    Mirrors the two real cases in blueprintx#109 — a file added to
    ``templates/python-common/`` after a project was scaffolded, never backfilled.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    path_blueprintx = tmp_path / "blueprintx"
    _seed_fake_blueprintx_checkout(path_blueprintx)
    path_project = tmp_path / "project"
    _write(path_project / ".blueprintx-provenance.yaml", str_text="tier: mvc-service-native-db\n")
    _write(path_project / "bin" / "check_complexity.sh", str_text="#!/bin/bash\n")
    return _run_template_drift(
        ["--root", str(path_project), "--blueprintx-root", str(path_blueprintx)]
    )


def test_template_drift_reports_a_file_the_project_never_received_exit_code(
    cls_result_template_drift_reports_a_file_the: object,
) -> None:
    """Template drift reports a file the project never received exit code."""
    cls_result = cls_result_template_drift_reports_a_file_the

    assert cls_result.returncode == 0


def test_template_drift_reports_a_file_the_project_never_reporting_drift_detected(
    cls_result_template_drift_reports_a_file_the: object,
) -> None:
    """Template drift reports a file the project never reporting drift detected."""
    cls_result = cls_result_template_drift_reports_a_file_the

    assert "drift detected" in cls_result.stdout.lower()


def test_template_drift_reports_a_file_the_project_never_reporting_codespellrc(
    cls_result_template_drift_reports_a_file_the: object,
) -> None:
    """Template drift reports a file the project never reporting codespellrc."""
    cls_result = cls_result_template_drift_reports_a_file_the

    assert ".codespellrc" in cls_result.stdout


@pytest.fixture
def cls_result_template_drift_clean_when_every_required(tmp_path: Path) -> object:
    """Arrange the case below.

    The restore half of the witness: nothing missing reports a clean pass, not silence.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest's per-test temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_result, as arranged.
    """
    path_blueprintx = tmp_path / "blueprintx"
    _seed_fake_blueprintx_checkout(path_blueprintx)
    path_project = tmp_path / "project"
    _write(path_project / ".blueprintx-provenance.yaml", str_text="tier: mvc-service-native-db\n")
    _write(path_project / ".codespellrc", str_text="ignore-words-list =\n")
    _write(path_project / "bin" / "check_complexity.sh", str_text="#!/bin/bash\n")
    return _run_template_drift(
        ["--root", str(path_project), "--blueprintx-root", str(path_blueprintx)]
    )


def test_template_drift_clean_when_every_required_path_is_present_exit_code(
    cls_result_template_drift_clean_when_every_required: object,
) -> None:
    """Template drift clean when every required path is present exit code."""
    cls_result = cls_result_template_drift_clean_when_every_required

    assert cls_result.returncode == 0


def test_template_drift_clean_when_every_reporting_no_template_drift_detected(
    cls_result_template_drift_clean_when_every_required: object,
) -> None:
    """Template drift clean when every reporting no template drift detected."""
    cls_result = cls_result_template_drift_clean_when_every_required

    assert "no template drift detected" in cls_result.stdout.lower()


def _materialise_run_sh(path_root: Path) -> Path:
    """Build a throwaway project tree with ``run.sh`` + its libs, ready to invoke.

    Seeds the pieces ``run.sh`` needs before it reaches ``run_entrypoint``: a ``src/main.py``
    entrypoint and an executable, up-to-date stub project venv, so ``ensure_runtime_env``
    short-circuits ("using existing virtualenv") without touching Poetry or pip. The stub
    venv "python" just echoes its own argv, which is what makes a forwarded token observable.

    Parameters
    ----------
    path_root : pathlib.Path
        Project root to build.

    Returns
    -------
    pathlib.Path
        Path to the copied ``run.sh`` inside the throwaway tree.
    """
    path_script = _materialise_gate_tree(path_root, str_script="run.sh")
    _write(path_root / "pyproject.toml", str_text="[tool.poetry]\n")
    _write(path_root / "src" / "main.py", str_text='"""Entrypoint stub."""\n')

    path_python = path_root / ".venv" / "bin" / "python"
    _write(path_python, str_text="#!/bin/sh\nprintf 'ARG:%s\\n' \"$@\"\n")
    path_python.chmod(0o755)
    float_future = time.time() + 60
    os.utime(path_python, (float_future, float_future))
    return path_script


def _run_run_sh(path_script: Path, *, list_args: list[str]) -> subprocess.CompletedProcess[str]:
    """Invoke the materialised ``run.sh`` with extra CLI arguments.

    Parameters
    ----------
    path_script : pathlib.Path
        The copied ``run.sh``, as returned by ``_materialise_run_sh``.
    list_args : list[str]
        Extra tokens to pass, mimicking ``poe run <these>``.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script), *list_args],
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=60,
    )


@pytest.fixture
def arranged_run_forwards_an_argument_to_the(tmp_path: Path) -> tuple:
    """Arrange this case: the should-fail control for blueprintx#252.

    Before the fix, ``run_entrypoint`` invoked ``python -m <module>`` on all three resolution
    branches with no ``"$@"`` — a token like ``poe run reconcile`` reached ``main()`` and was
    silently dropped two hops later, so the default pipeline ran instead of failing or
    selecting anything. The stub venv python echoes its own argv, so the forwarded token is
    directly observable.

    Only the executable-venv branch is exercised: the Poetry and bare ``$PYTHON`` branches of
    ``run_entrypoint`` are reachable only after a bootstrap that leaves no venv python, and
    both bootstrap paths return non-zero in that state, so ``main`` never gets there.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_run_sh(tmp_path)
    cls_result = _run_run_sh(path_script, list_args=["reconcile", "two words"])
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


@pytest.mark.skipif(
    not _bin_script("run.sh").exists(), reason="run.sh ships to service tiers only"
)
def test_run_forwards_an_argument_to_the_entrypoint_exit_code(
    arranged_run_forwards_an_argument_to_the: tuple,
) -> None:
    """Run forwards an argument to the entrypoint exit code."""
    cls_result, str_all = arranged_run_forwards_an_argument_to_the

    assert cls_result.returncode == 0, f"run.sh did not exit cleanly: {str_all}"


@pytest.mark.skipif(
    not _bin_script("run.sh").exists(), reason="run.sh ships to service tiers only"
)
def test_run_forwards_an_argument_to_the_checking_result_stdout_splitlines_4(
    arranged_run_forwards_an_argument_to_the: tuple,
) -> None:
    """Run forwards an argument to the checking result stdout splitlines 4."""
    cls_result, str_all = arranged_run_forwards_an_argument_to_the

    assert cls_result.stdout.splitlines()[-4:] == [
        "ARG:-m",
        "ARG:src.main",
        "ARG:reconcile",
        "ARG:two words",
    ], str_all


@pytest.fixture
def arranged_run_with_no_extra_argument_still(tmp_path: Path) -> tuple:
    """Arrange this case: forwarding ``"$@"`` must not break the existing zero-argument invocation.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_all, as arranged.
    """
    path_script = _materialise_run_sh(tmp_path)
    cls_result = _run_run_sh(path_script, list_args=[])
    str_all = cls_result.stdout + cls_result.stderr
    return cls_result, str_all


@pytest.mark.skipif(
    not _bin_script("run.sh").exists(), reason="run.sh ships to service tiers only"
)
def test_run_with_no_extra_argument_still_calls_the_entrypoint_exit_code(
    arranged_run_with_no_extra_argument_still: tuple,
) -> None:
    """Run with no extra argument still calls the entrypoint exit code."""
    cls_result, str_all = arranged_run_with_no_extra_argument_still

    assert cls_result.returncode == 0, f"run.sh did not exit cleanly: {str_all}"


@pytest.mark.skipif(
    not _bin_script("run.sh").exists(), reason="run.sh ships to service tiers only"
)
def test_run_with_no_extra_argument_still_calls_checking_result_stdout_splitlines_2(
    arranged_run_with_no_extra_argument_still: tuple,
) -> None:
    """Run with no extra argument still calls checking result stdout splitlines 2."""
    cls_result, str_all = arranged_run_with_no_extra_argument_still

    assert cls_result.stdout.splitlines()[-2:] == ["ARG:-m", "ARG:src.main"], str_all


_TUPLE_VENV_SH_TOOLS = ("basename", "cat", "cp", "date", "dirname", "grep", "head", "mkdir", "rm")


def _link_tool(path_dir: Path, *, str_tool: str) -> None:
    """Wrap one host tool in a directory so a hermetic ``PATH`` can still resolve it.

    A wrapper, not a symlink: on Windows a link named ``dirname`` to ``dirname.EXE`` is not
    found by bash, and the binary loses the directory its MSYS DLL is loaded from.

    Parameters
    ----------
    path_dir : pathlib.Path
        The directory that will stand in for ``/usr/bin``.
    str_tool : str
        The command name to link.

    Returns
    -------
    None
    """
    str_target = Path(shutil.which(str_tool) or "/bin/false").as_posix()
    path_link = _write(path_dir / str_tool, str_text=f'#!/bin/bash\nexec "{str_target}" "$@"\n')
    path_link.chmod(0o755)


def _stage_tools_dir(path_root: Path) -> Path:
    """Build a ``PATH`` directory holding only the tools ``venv.sh`` needs and no Python.

    Parameters
    ----------
    path_root : pathlib.Path
        Throwaway project root; the directory is created beneath it.

    Returns
    -------
    pathlib.Path
        The tools directory.
    """
    path_tools = path_root / "_tools"
    path_tools.mkdir(parents=True)
    tuple(map(lambda str_tool: _link_tool(path_tools, str_tool=str_tool), _TUPLE_VENV_SH_TOOLS))
    return path_tools


def _write_stub_python(path_dir: Path, *, int_in_venv: int) -> Path:
    """Write a ``python3`` stub that logs its argv and answers only what ``venv.sh`` asks first.

    ``--version`` answers, ``-c`` exits ``int_in_venv`` (0 means "I am a venv interpreter",
    which is what ``python_in_venv`` reads), ``-m venv <dir>`` creates ``<dir>/bin`` and every
    other invocation (pip, poetry) fails, which is what forces the pip fallback.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory to hold the stub and its ``calls.log``.
    int_in_venv : int
        Exit code of ``python3 -c ...``.

    Returns
    -------
    pathlib.Path
        The call log the stub appends to.
    """
    path_log = path_dir / "calls.log"
    path_stub = _write(
        path_dir / "python3",
        str_text=f'#!/bin/bash\nprintf "%s\\n" "$*" >>"{path_log}"\ncase "$1" in\n'
        f'--version) echo "Python 3.12.2" ;;\n-c) exit {int_in_venv} ;;\n'
        '-m) [ "$2" = venv ] && mkdir -p "$3/bin" || exit 1 ;;\n*) exit 1 ;;\nesac\n',
    )
    path_stub.chmod(0o755)
    path_log.touch()
    return path_log


def _run_venv_sh(
    path_script: Path, *, list_path_dirs: list[Path], dict_extra_env: Mapping[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run ``venv.sh`` with a constructed environment so the host's Python never leaks in.

    Parameters
    ----------
    path_script : pathlib.Path
        The copied ``venv.sh``.
    list_path_dirs : list[pathlib.Path]
        ``PATH`` entries, first wins.
    dict_extra_env : Mapping[str, str]
        Variables added on top of ``PATH`` and ``HOME`` (e.g. ``VIRTUAL_ENV``).

    Returns
    -------
    subprocess.CompletedProcess[str]
        The completed run.
    """
    dict_env = {
        "PATH": os.pathsep.join(map(str, list_path_dirs)),
        "HOME": str(path_script.parent),
        **dict_extra_env,
    }
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script)],
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=60,
        env=dict_env,
    )


def _stage_venv_project(path_root: Path) -> tuple[Path, Path, Path]:
    """Copy ``venv.sh`` and its libs into a project tree and add the tools directory.

    Parameters
    ----------
    path_root : pathlib.Path
        Project root to build.

    Returns
    -------
    tuple[pathlib.Path, pathlib.Path, pathlib.Path]
        The copied ``venv.sh``, the tools directory and the ``.venv/bin`` directory path (not
        yet created).
    """
    path_script = _materialise_gate_tree(path_root, str_script="venv.sh")
    shutil.copy(_bin_script("ensure_env.sh"), path_script.parent / "ensure_env.sh")
    return path_script, _stage_tools_dir(path_root), path_root / ".venv" / "bin"


@pytest.fixture(scope="module")  # fixture-scope-ok: one shared read-only run
def tuple_inside_venv_with_base(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[subprocess.CompletedProcess[str], Path, Path, Path]:
    """Run ``venv.sh`` with ``.venv/bin`` first on ``PATH`` and a base python behind it.

    Parameters
    ----------
    tmp_path_factory : pytest.TempPathFactory
        Pytest factory for the module-scoped throwaway tree.

    Returns
    -------
    tuple
        The completed run, the project root, the venv stub's call log and the base stub's.
    """
    path_root = tmp_path_factory.mktemp("inside_venv_with_base")
    path_script, path_tools, path_venv_bin = _stage_venv_project(path_root)
    path_venv_bin.mkdir(parents=True)
    _write(path_root / ".venv" / "sentinel.txt", str_text="keep me\n")
    path_venv_log = _write_stub_python(path_venv_bin, int_in_venv=0)
    path_base = path_root / "_base"
    path_base.mkdir()
    path_base_log = _write_stub_python(path_base, int_in_venv=1)
    cls_result = _run_venv_sh(
        path_script,
        list_path_dirs=[path_venv_bin, path_base, path_tools],
        dict_extra_env={"VIRTUAL_ENV": str(path_root / ".venv")},
    )
    return cls_result, path_root, path_venv_log, path_base_log


@pytest.fixture(scope="module")  # fixture-scope-ok: one shared read-only run
def tuple_inside_venv_no_base(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[subprocess.CompletedProcess[str], Path, Path]:
    """Run ``venv.sh`` from inside the project venv when no interpreter exists outside it.

    Parameters
    ----------
    tmp_path_factory : pytest.TempPathFactory
        Pytest factory for the module-scoped throwaway tree.

    Returns
    -------
    tuple
        The completed run, the project root and the venv stub's call log.
    """
    path_root = tmp_path_factory.mktemp("inside_venv_no_base")
    path_script, path_tools, path_venv_bin = _stage_venv_project(path_root)
    path_venv_bin.mkdir(parents=True)
    _write(path_root / ".venv" / "sentinel.txt", str_text="keep me\n")
    path_venv_log = _write_stub_python(path_venv_bin, int_in_venv=0)
    cls_result = _run_venv_sh(
        path_script,
        list_path_dirs=[path_venv_bin, path_tools],
        dict_extra_env={"VIRTUAL_ENV": str(path_root / ".venv")},
    )
    return cls_result, path_root, path_venv_log


@pytest.fixture(scope="module")  # fixture-scope-ok: one shared read-only run
def tuple_fresh_clone(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[subprocess.CompletedProcess[str], Path, Path]:
    """Run ``venv.sh`` on a fresh clone: no ``.venv`` yet, only a base interpreter on ``PATH``.

    Parameters
    ----------
    tmp_path_factory : pytest.TempPathFactory
        Pytest factory for the module-scoped throwaway tree.

    Returns
    -------
    tuple
        The completed run, the project root and the base stub's call log.
    """
    path_root = tmp_path_factory.mktemp("fresh_clone")
    path_script, path_tools, _ = _stage_venv_project(path_root)
    path_base = path_root / "_base"
    path_base.mkdir()
    path_base_log = _write_stub_python(path_base, int_in_venv=1)
    cls_result = _run_venv_sh(
        path_script, list_path_dirs=[path_base, path_tools], dict_extra_env={}
    )
    return cls_result, path_root, path_base_log


def test_venv_sh_from_inside_the_project_venv_fails_instead_of_reporting_success(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """Recreating ``.venv`` from inside it must exit non-zero, never look like success."""
    cls_result, _, _, _ = tuple_inside_venv_with_base

    assert cls_result.returncode != 0


@pytest.mark.skipif(_STR_GIT is None, reason="git not available -- integration guard only")
def test_venv_sh_never_trusts_a_folder_owned_by_someone_else(tmp_path: Path) -> None:
    """Environment setup must not write ``safe.directory``: only ``poe precommit`` may.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest throwaway dir holding the project, a git repository and a fake home.
    """
    path_script = _materialise_gate_tree(tmp_path / "project", str_script="venv.sh")
    shutil.copy(_bin_script("precommit.sh"), path_script.parent / "precommit.sh")
    str_text = path_script.read_text(encoding="utf-8")
    path_script.write_text(str_text.replace('\nmain "$@"\n', "\n"), encoding="utf-8")
    path_config = tmp_path / "gitconfig"
    subprocess.run(  # noqa: S603 - fixed argv
        [str(_STR_GIT), "init", "-q", str(tmp_path / "project")], check=True
    )

    subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, "-c", 'source "$1"; install_git_hooks', "_", path_script.as_posix()],
        capture_output=True,
        check=True,
        cwd=tmp_path / "project",
        env={
            **os.environ,
            "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1",
            "GIT_CONFIG_GLOBAL": str(path_config),
            "HOME": str(tmp_path),
        },
    )

    assert not path_config.exists()


def test_venv_sh_seeds_env_before_bootstrap_init() -> None:
    """``main`` must seed ``.env`` first: the pip fallback prunes DB drivers by it."""
    str_main = _bin_script("venv.sh").read_text(encoding="utf-8").split("\nmain() {", 1)[1]
    assert str_main.index("ensure_env.sh") < str_main.index("bootstrap_init")


def test_venv_sh_from_inside_the_project_venv_keeps_the_venv(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """The should-fail control for blueprintx#871: ``rm -rf .venv`` must not run from inside it."""
    _, path_root, _, _ = tuple_inside_venv_with_base

    assert (path_root / ".venv" / "sentinel.txt").exists()


def test_venv_sh_from_inside_the_project_venv_names_the_remedy(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """The refusal tells the user what to do instead of dying on a deleted interpreter."""
    cls_result, _, _, _ = tuple_inside_venv_with_base

    assert "from a shell outside" in cls_result.stdout + cls_result.stderr


def test_venv_sh_from_inside_the_project_venv_never_recreates_the_venv(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """The base interpreter is never asked to build a venv over the one in use."""
    _, _, _, path_base_log = tuple_inside_venv_with_base

    assert "-m venv" not in path_base_log.read_text(encoding="utf-8")


def test_venv_sh_from_inside_the_project_venv_bootstraps_with_the_base_interpreter(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """``python3`` on ``PATH`` is the venv's, so the pip bootstrap must use the one behind it."""
    _, _, _, path_base_log = tuple_inside_venv_with_base

    assert "-m pip install" in path_base_log.read_text(encoding="utf-8")


def test_venv_sh_from_inside_the_project_venv_never_uses_the_venv_interpreter_for_pip(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """The venv's own interpreter is only probed, never asked to install into itself."""
    _, _, path_venv_log, _ = tuple_inside_venv_with_base

    assert "-m pip" not in path_venv_log.read_text(encoding="utf-8")


def test_venv_sh_installs_poetry_with_user_scheme_on_a_base_interpreter(
    tuple_inside_venv_with_base: tuple[subprocess.CompletedProcess[str], Path, Path, Path],
) -> None:
    """Outside a venv ``--user`` is correct and stays, so restricted hosts keep working."""
    _, _, _, path_base_log = tuple_inside_venv_with_base

    assert "--user" in path_base_log.read_text(encoding="utf-8")


def test_venv_sh_never_passes_user_to_pip_when_only_a_venv_interpreter_exists(
    tuple_inside_venv_no_base: tuple[subprocess.CompletedProcess[str], Path, Path],
) -> None:
    """``pip install --user`` inside a virtualenv always fails, so it must not be attempted."""
    _, _, path_venv_log = tuple_inside_venv_no_base

    assert "--user" not in path_venv_log.read_text(encoding="utf-8")


def test_venv_sh_with_only_a_venv_interpreter_still_keeps_the_venv(
    tuple_inside_venv_no_base: tuple[subprocess.CompletedProcess[str], Path, Path],
) -> None:
    """No base interpreter is a reason to fail, not a reason to delete the venv in use."""
    _, path_root, _ = tuple_inside_venv_no_base

    assert (path_root / ".venv" / "sentinel.txt").exists()


def test_venv_sh_on_a_fresh_clone_builds_the_venv_with_the_base_interpreter(
    tuple_fresh_clone: tuple[subprocess.CompletedProcess[str], Path, Path],
) -> None:
    """With no ``.venv`` and nothing to be inside of, the guard must not refuse to bootstrap."""
    _, _, path_base_log = tuple_fresh_clone

    assert "-m venv" in path_base_log.read_text(encoding="utf-8")


def test_ensure_env_without_an_example_is_an_info_no_op(tmp_path: Path) -> None:
    """A library tier ships no ``.env.example``: ``ensure_env`` exits 0 and prints no failure."""
    path_script = _materialise_gate_tree(tmp_path, str_script="ensure_env.sh")

    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script)],
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=60,
    )
    str_all = cls_result.stdout + cls_result.stderr

    assert (cls_result.returncode, "[✗]" in str_all, "nothing to seed" in str_all) == (
        0,
        False,
        True,
    ), str_all


def test_ensure_env_with_an_example_still_seeds_the_env_file(tmp_path: Path) -> None:
    """The no-op for a missing template must not weaken the seeding it exists for."""
    path_script = _materialise_gate_tree(tmp_path, str_script="ensure_env.sh")
    _write(tmp_path / ".env.example", str_text="KEY=value\n")

    subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script)],
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=60,
    )

    assert (tmp_path / ".env").read_text(encoding="utf-8") == "KEY=value\n"


def _stub_curl_returning_404(path_dir: Path) -> Path:
    """Write a ``curl`` stub that logs its arguments and answers 404.

    Parameters
    ----------
    path_dir : pathlib.Path
        Directory that becomes the head of ``PATH``.

    Returns
    -------
    pathlib.Path
        The log file the stub appends every argument line to.
    """
    path_log = path_dir / "curl_calls.log"
    path_stub = path_dir / "curl"
    path_stub.write_text(
        f'#!/bin/bash\nprintf \'%s\\n\' "$@" >> "{path_log}"\nprintf 404\n', encoding="utf-8"
    )
    path_stub.chmod(0o755)
    return path_log


@pytest.fixture
def arranged_check_urls_scans_every_filename_passed(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A URL living only in the second file must still be probed and fail the run.

    Before blueprintx#1045 the first filename became the ``find`` root, so a commit staging
    two files scanned only the first. The probe is a stub: no network is touched.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        path_log, cls_result, as arranged.
    """
    path_bin = tmp_path / "stubs"
    path_bin.mkdir()
    path_log = _stub_curl_returning_404(path_bin)
    (tmp_path / "first.py").write_text('"""No links here."""\n', encoding="utf-8")
    (tmp_path / "second.py").write_text(f'"""See {_URL_404} for details."""\n', encoding="utf-8")
    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(_bin_script("test_urls_docstrings.sh")), "first.py", "second.py"],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{path_bin}{os.pathsep}{os.environ['PATH']}",
            "URL_CHECK_CACHE_DIR": str(tmp_path / "isolated_cache"),
        },
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    return path_log, cls_result


def test_check_urls_scans_every_filename_passed_not_only_the_first_exit_code(
    arranged_check_urls_scans_every_filename_passed: tuple,
) -> None:
    """Check urls scans every filename passed not only the first exit code."""
    _, cls_result = arranged_check_urls_scans_every_filename_passed

    assert cls_result.returncode != 0, cls_result.stdout + cls_result.stderr


def test_check_urls_scans_every_filename_passed_not_only_the_first_checking_url_404(
    arranged_check_urls_scans_every_filename_passed: tuple,
) -> None:
    """Check urls scans every filename passed not only the first checking url 404."""
    path_log, _ = arranged_check_urls_scans_every_filename_passed

    assert _URL_404 in path_log.read_text(encoding="utf-8")


def _run_url_hook_with_stub_curl(
    path_root: Path, *, path_stub_dir: Path, list_args: list[str], dict_env: dict[str, str]
) -> subprocess.CompletedProcess:
    """Run the check-urls hook with a stubbed ``curl`` at the head of ``PATH``.

    Parameters
    ----------
    path_root : pathlib.Path
        The hook's CWD.
    path_stub_dir : pathlib.Path
        Directory holding the ``curl`` stub.
    list_args : list[str]
        Arguments passed to the hook.
    dict_env : dict[str, str]
        Extra environment variables.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(_bin_script("test_urls_docstrings.sh")), *list_args],
        cwd=path_root,
        env={**os.environ, "PATH": f"{path_stub_dir}{os.pathsep}{os.environ['PATH']}", **dict_env},
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(_STR_GIT is None, reason="git not available -- integration guard only")
def test_check_urls_cache_defaults_to_the_git_common_dir(
    tmp_path: Path, *, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no override, a probed URL is cached under ``.git/url_check_cache``."""
    monkeypatch.delenv("URL_CHECK_CACHE_DIR", raising=False)
    subprocess.run([str(_STR_GIT), "init", "-q", str(tmp_path)], check=True)  # noqa: S603 - fixed argv
    path_bin = tmp_path / "stubs"
    path_bin.mkdir()
    _stub_curl_returning_404(path_bin)
    (tmp_path / "mod.py").write_text(f'"""See {_URL_404}."""\n', encoding="utf-8")

    _run_url_hook_with_stub_curl(
        tmp_path, path_stub_dir=path_bin, list_args=["mod.py"], dict_env={}
    )

    assert list((tmp_path / ".git" / "url_check_cache").iterdir())


@pytest.mark.parametrize("str_status", ["000", "403", "408", "429", "503"])
def test_check_urls_does_not_cache_an_unstable_answer(tmp_path: Path, *, str_status: str) -> None:
    """No HTTP answer, a bot block, a timeout, a rate limit or a 5xx must never be cached."""
    path_bin = tmp_path / "stubs"
    path_bin.mkdir()
    (path_bin / "curl").write_text(f"#!/bin/bash\nprintf {str_status}\n", encoding="utf-8")
    (path_bin / "curl").chmod(0o755)
    (path_bin / "wget").write_text("#!/bin/bash\nexit 1\n", encoding="utf-8")
    (path_bin / "wget").chmod(0o755)
    (tmp_path / "mod.py").write_text(f'"""See {_URL_404}."""\n', encoding="utf-8")
    path_cache = tmp_path / "cache"

    _run_url_hook_with_stub_curl(
        tmp_path,
        path_stub_dir=path_bin,
        list_args=["mod.py"],
        dict_env={"URL_CHECK_CACHE_DIR": str(path_cache)},
    )

    assert not list(path_cache.iterdir())


@pytest.fixture
def arranged_check_urls_reprobes_an_unstable_answer(tmp_path: Path, *, str_status: str) -> tuple:
    """Arrange the case below.

    An unstable answer cached by an older script is a miss: the URL is probed again.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.
    str_status : str
        Input of the arrangement.

    Returns
    -------
    tuple
        path_cache, str_key, cls_result, as arranged.
    """
    path_bin = tmp_path / "stubs"
    path_bin.mkdir()
    (path_bin / "curl").write_text("#!/bin/bash\nprintf 200\n", encoding="utf-8")
    (path_bin / "curl").chmod(0o755)
    (tmp_path / "mod.py").write_text(f'"""See {_URL_404} for details"""\n', encoding="utf-8")
    path_cache = tmp_path / "cache"
    path_cache.mkdir()
    str_key = hashlib.md5(_URL_404.encode(), usedforsecurity=False).hexdigest()
    (path_cache / str_key).write_text(f"{str_status}\n", encoding="utf-8")
    cls_result = _run_url_hook_with_stub_curl(
        tmp_path,
        path_stub_dir=path_bin,
        list_args=["mod.py"],
        dict_env={"URL_CHECK_CACHE_DIR": str(path_cache)},
    )
    return path_cache, str_key, cls_result


@pytest.mark.parametrize("str_status", ["403", "408", "429"])
def test_check_urls_reprobes_an_unstable_answer_already_cached_exit_code(
    arranged_check_urls_reprobes_an_unstable_answer: tuple, *, str_status: str
) -> None:
    """Check urls reprobes an unstable answer already cached exit code."""
    _, _, cls_result = arranged_check_urls_reprobes_an_unstable_answer

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


@pytest.mark.parametrize("str_status", ["403", "408", "429"])
def test_check_urls_reprobes_an_unstable_answer_checking_path_cache_str_key_read(
    arranged_check_urls_reprobes_an_unstable_answer: tuple, *, str_status: str
) -> None:
    """Check urls reprobes an unstable answer checking path cache str key read."""
    path_cache, str_key, _ = arranged_check_urls_reprobes_an_unstable_answer

    assert (path_cache / str_key).read_text(encoding="utf-8").strip() == "200"


@pytest.mark.parametrize("str_punct", [".", ":", "..", "?"])
def test_check_urls_drops_sentence_punctuation_after_a_url(
    tmp_path: Path, *, str_punct: str
) -> None:
    """A URL ending a sentence is probed and cached without the trailing punctuation."""
    path_bin = tmp_path / "stubs"
    path_bin.mkdir()
    (path_bin / "curl").write_text("#!/bin/bash\nprintf 200\n", encoding="utf-8")
    (path_bin / "curl").chmod(0o755)
    (tmp_path / "mod.py").write_text(f'"""See {_URL_404}{str_punct}"""\n', encoding="utf-8")
    path_cache = tmp_path / "cache"

    cls_result = _run_url_hook_with_stub_curl(
        tmp_path,
        path_stub_dir=path_bin,
        list_args=["mod.py"],
        dict_env={"URL_CHECK_CACHE_DIR": str(path_cache)},
    )

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr
    str_key = hashlib.md5(_URL_404.encode(), usedforsecurity=False).hexdigest()
    assert [path_entry.name for path_entry in path_cache.iterdir()] == [str_key]


def test_check_urls_fails_on_a_path_that_does_not_exist(tmp_path: Path) -> None:
    """A typo'd explicit path must fail, never report ``All docstring URLs are reachable``."""
    cls_result = _run_url_hook_with_stub_curl(
        tmp_path,
        path_stub_dir=tmp_path,
        list_args=["no_such_dir"],
        dict_env={"URL_CHECK_CACHE_DIR": str(tmp_path / "cache")},
    )

    assert cls_result.returncode != 0, cls_result.stdout + cls_result.stderr


def _stage_poetry_exec(path_root: Path, *, str_missing_output: str) -> tuple[Path, dict[str, str]]:
    """Copy ``poetry_exec.sh`` beside a stub ``poetry`` whose dep check reports a given state.

    Parameters
    ----------
    path_root : pathlib.Path
        Throwaway project root.
    str_missing_output : str
        What the pyproject dependency check prints; empty means nothing is missing.

    Returns
    -------
    tuple[Path, dict[str, str]]
        The staged script and the environment that puts the stub first on ``PATH``.
    """
    path_bin = path_root / "bin"
    path_bin.mkdir()
    shutil.copy(_bin_script("poetry_exec.sh"), path_bin / "poetry_exec.sh")
    _materialise_bin_lib(path_bin)
    path_stubs = path_root / "_stubs"
    path_stubs.mkdir()
    path_poetry = path_stubs / "poetry"
    path_poetry.write_text(
        '#!/bin/bash\n[[ "$*" == *missing_deps.py* ]] && '
        '{ printf \'%s\' "$MISSING_OUT"; exit "${CHECK_EXIT:-0}"; }\n'
        '[ "$1" = "run" ] && echo RAN\nexit 0\n',
        encoding="utf-8",
    )
    path_poetry.chmod(0o755)
    dict_env = dict(os.environ)
    dict_env.pop("LOG_FILE", None)
    dict_env.pop("FORCE_COLOR", None)
    dict_env.pop("CLICOLOR_FORCE", None)
    dict_env.pop("NO_COLOR", None)
    dict_env["PATH"] = f"{path_stubs}{os.pathsep}{dict_env['PATH']}"
    dict_env["MISSING_OUT"] = str_missing_output
    return path_bin / "poetry_exec.sh", dict_env


def _run_staged_poetry_exec(
    path_script: Path, *, dict_env: dict[str, str]
) -> subprocess.CompletedProcess:
    """Run the staged ``poetry_exec.sh run python gate.py`` and capture its output.

    Parameters
    ----------
    path_script : pathlib.Path
        The staged script.
    dict_env : dict[str, str]
        Environment from ``_stage_poetry_exec``.

    Returns
    -------
    subprocess.CompletedProcess
        The finished run.
    """
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script), "run", "python", "gate.py"],
        env=dict_env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


@pytest.fixture
def cls_run_poetry_run_with_missing_declared_deps(tmp_path: Path) -> object:
    """Arrange the case below.

    A venv lacking declared packages must not reach the gate and die in a traceback.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_run, as arranged.
    """
    path_script, dict_env = _stage_poetry_exec(
        tmp_path, str_missing_output="missing: pyyaml\nmissing: defusedxml\n"
    )
    return _run_staged_poetry_exec(path_script, dict_env=dict_env)


def test_poetry_run_with_missing_declared_deps_fails_with_one_exit_code(
    cls_run_poetry_run_with_missing_declared_deps: object,
) -> None:
    """Poetry run with missing declared deps fails with one exit code."""
    cls_run = cls_run_poetry_run_with_missing_declared_deps

    assert cls_run.returncode != 0, cls_run.stdout


def test_poetry_run_with_missing_declared_deps_fails_with_one_not_reporting_ran(
    cls_run_poetry_run_with_missing_declared_deps: object,
) -> None:
    """Poetry run with missing declared deps fails with one not reporting ran."""
    cls_run = cls_run_poetry_run_with_missing_declared_deps

    assert "RAN" not in cls_run.stdout


def test_poetry_run_with_missing_declared_deps_fails_with_one_reporting_pyyaml(
    cls_run_poetry_run_with_missing_declared_deps: object,
) -> None:
    """Poetry run with missing declared deps fails with one reporting pyyaml."""
    cls_run = cls_run_poetry_run_with_missing_declared_deps

    assert "pyyaml" in cls_run.stderr


def test_poetry_run_with_missing_declared_deps_reporting_poetry_install_with_dev(
    cls_run_poetry_run_with_missing_declared_deps: object,
) -> None:
    """Poetry run with missing declared deps reporting poetry install with dev."""
    cls_run = cls_run_poetry_run_with_missing_declared_deps

    assert "poetry install --with dev" in cls_run.stderr


@pytest.fixture
def cls_run_poetry_run_with_failing_dependency_check(tmp_path: Path) -> object:
    """Arrange the case below.

    A checker that crashes must stop the run with a line saying so, never a bare abort.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_run, as arranged.
    """
    path_script, dict_env = _stage_poetry_exec(tmp_path, str_missing_output="")
    dict_env["CHECK_EXIT"] = "1"
    return _run_staged_poetry_exec(path_script, dict_env=dict_env)


def test_poetry_run_with_failing_dependency_check_explains_itself_exit_code(
    cls_run_poetry_run_with_failing_dependency_check: object,
) -> None:
    """Poetry run with failing dependency check explains itself exit code."""
    cls_run = cls_run_poetry_run_with_failing_dependency_check

    assert cls_run.returncode != 0, cls_run.stdout


def test_poetry_run_with_failing_dependency_check_explains_itself_not_reporting_ran(
    cls_run_poetry_run_with_failing_dependency_check: object,
) -> None:
    """Poetry run with failing dependency check explains itself not reporting ran."""
    cls_run = cls_run_poetry_run_with_failing_dependency_check

    assert "RAN" not in cls_run.stdout


def test_poetry_run_with_failing_dependency_check_checking_could_not_check_the_venv(
    cls_run_poetry_run_with_failing_dependency_check: object,
) -> None:
    """Poetry run with failing dependency check checking could not check the venv."""
    cls_run = cls_run_poetry_run_with_failing_dependency_check

    assert "Could not check the venv's dependencies" in cls_run.stderr


@pytest.fixture
def cls_run_poetry_run_ignores_poetry_notices_on(tmp_path: Path) -> object:
    """Arrange the case below.

    A notice Poetry prints to stdout is not a dependency name and must not block the run.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_run, as arranged.
    """
    path_script, dict_env = _stage_poetry_exec(
        tmp_path, str_missing_output="Creating virtualenv demo in /x\n"
    )
    return _run_staged_poetry_exec(path_script, dict_env=dict_env)


def test_poetry_run_ignores_poetry_notices_on_stdout_exit_code(
    cls_run_poetry_run_ignores_poetry_notices_on: object,
) -> None:
    """Poetry run ignores poetry notices on stdout exit code."""
    cls_run = cls_run_poetry_run_ignores_poetry_notices_on

    assert cls_run.returncode == 0, cls_run.stderr


def test_poetry_run_ignores_poetry_notices_on_stdout_reporting_ran(
    cls_run_poetry_run_ignores_poetry_notices_on: object,
) -> None:
    """Poetry run ignores poetry notices on stdout reporting ran."""
    cls_run = cls_run_poetry_run_ignores_poetry_notices_on

    assert "RAN" in cls_run.stdout


@pytest.fixture
def cls_run_poetry_run_checks_with_the_project(tmp_path: Path) -> object:
    """Arrange the case below.

    The check must not pay a second Poetry start-up when the in-project venv exists.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_run, as arranged.
    """
    path_script, dict_env = _stage_poetry_exec(tmp_path, str_missing_output="")
    dict_env["CHECK_EXIT"] = "9"
    path_python = tmp_path / ".venv" / "bin" / "python"
    path_python.parent.mkdir(parents=True)
    path_python.write_text("#!/bin/bash\necho 'missing: pyyaml'\n", encoding="utf-8")
    path_python.chmod(0o755)
    return _run_staged_poetry_exec(path_script, dict_env=dict_env)


def test_poetry_run_checks_with_the_project_venv_interpreter_not_reporting_pyyaml(
    cls_run_poetry_run_checks_with_the_project: object,
) -> None:
    """Poetry run checks with the project venv interpreter not reporting pyyaml."""
    cls_run = cls_run_poetry_run_checks_with_the_project

    assert "pyyaml" in cls_run.stderr, cls_run.stderr


def test_poetry_run_checks_with_the_project_venv_not_reporting_could_not_check(
    cls_run_poetry_run_checks_with_the_project: object,
) -> None:
    """Poetry run checks with the project venv not reporting could not check."""
    cls_run = cls_run_poetry_run_checks_with_the_project

    assert "Could not check" not in cls_run.stderr


def test_poetry_run_checks_with_the_project_venv_interpreter_not_not_reporting_ran(
    cls_run_poetry_run_checks_with_the_project: object,
) -> None:
    """Poetry run checks with the project venv interpreter not not reporting ran."""
    cls_run = cls_run_poetry_run_checks_with_the_project

    assert "RAN" not in cls_run.stdout


@pytest.fixture
def cls_run_poetry_run_with_complete_venv_still(tmp_path: Path) -> object:
    """Arrange this case: the guard must be invisible when nothing is missing.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_run, as arranged.
    """
    path_script, dict_env = _stage_poetry_exec(tmp_path, str_missing_output="")
    return _run_staged_poetry_exec(path_script, dict_env=dict_env)


def test_poetry_run_with_complete_venv_still_runs_exit_code(
    cls_run_poetry_run_with_complete_venv_still: object,
) -> None:
    """Poetry run with complete venv still runs exit code."""
    cls_run = cls_run_poetry_run_with_complete_venv_still

    assert cls_run.returncode == 0, cls_run.stderr


def test_poetry_run_with_complete_venv_still_runs_reporting_ran(
    cls_run_poetry_run_with_complete_venv_still: object,
) -> None:
    """Poetry run with complete venv still runs reporting ran."""
    cls_run = cls_run_poetry_run_with_complete_venv_still

    assert "RAN" in cls_run.stdout


_STR_OPEN_TRACKERS_NEWEST_FIRST = '[{"number": 9}, {"number": 7}]'


def _run_track_mode(
    path_root: Path,
    *,
    str_report: str,
    str_open: str,
    str_fail_close: str = "",
    bool_fail_list: bool = False,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run ``test_urls_docstrings.sh --track`` against a stub ``gh``.

    Parameters
    ----------
    path_root : pathlib.Path
        Scratch directory used as CWD.
    str_report : str
        Content of the scan report.
    str_open : str
        JSON the stub serves for ``gh issue list``; the script's own ``--jq`` runs over it.
    str_fail_close : str
        Issue number whose ``gh issue close`` the stub fails; empty fails none.
    bool_fail_list : bool
        Whether the stub's ``gh issue list`` exits non-zero.

    Returns
    -------
    tuple[subprocess.CompletedProcess[str], list[str]]
        The finished process and one line per ``gh`` invocation, ``issue list`` excluded.
    """
    _skip_unless(
        shutil.which("jq") is not None, str_reason="jq is needed to apply the script's --jq"
    )
    path_bin = path_root / "stubs"
    path_bin.mkdir()
    path_log = path_root / "gh.log"
    path_json = path_root / "issues.json"
    path_json.write_text(str_open, encoding="utf-8")
    (path_bin / "gh").write_text(
        f'#!/bin/bash\necho "$*" >> "{path_log}"\n'
        f'[ "$2 $3" = "close {str_fail_close}" ] && exit 1\n[ "$2" = list ] || exit 0\n'
        f"{'exit 1' if bool_fail_list else ':'}\n"
        'while [ $# -gt 0 ]; do [ "$1" = --jq ] && str_jq="$2"; shift; done\n'
        f'set -o pipefail\njq -r "$str_jq" "{path_json}" | tr -d "\\r"\n',
        encoding="utf-8",
    )
    (path_bin / "gh").chmod(0o755)
    (path_root / "report.txt").write_text(str_report, encoding="utf-8")
    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(_bin_script("test_urls_docstrings.sh")), "--track", "report.txt"],
        cwd=path_root,
        env={**os.environ, "PATH": f"{path_bin}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    path_log.touch()
    list_lines = path_log.read_text(encoding="utf-8").splitlines()
    list_reads = [str_line for str_line in list_lines if str_line.startswith("issue list")]
    assert all("--label docstring-urls --state open" in str_line for str_line in list_reads)
    return cls_result, [
        str_line for str_line in list_lines if not str_line.startswith("issue list")
    ]


def test_track_mode_opens_a_tracker_for_a_dead_url(tmp_path: Path) -> None:
    """A failing scan with no open tracker creates one; runs in any generated project."""
    cls_result, list_calls = _run_track_mode(
        tmp_path, str_report="URL issue (404) in a.py (line 1): u\n", str_open="[]"
    )

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr
    assert list_calls == [
        "label create docstring-urls --color fbca04 "
        "--description A docstring URL no longer resolves --force",
        "issue create --title Dead docstring URLs --label docstring-urls "
        "--body-file docstring_urls_body.md",
    ]
    str_body = (tmp_path / "docstring_urls_body.md").read_text(encoding="utf-8")
    assert "<!-- docstring-urls-tracker -->" in str_body
    assert "URL issue (404) in a.py (line 1): u" in str_body


def test_track_mode_lists_only_open_docstring_url_trackers(tmp_path: Path) -> None:
    """The tracker lookup must carry the label and state filters, and must happen."""
    cls_result, _ = _run_track_mode(
        tmp_path, str_report="URL issue (404) in a.py (line 1): u\n", str_open="[]"
    )

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr
    list_lines = (tmp_path / "gh.log").read_text(encoding="utf-8").splitlines()
    list_reads = [str_line for str_line in list_lines if str_line.startswith("issue list")]
    assert len(list_reads) == 1
    assert "--label docstring-urls --state open" in list_reads[0]


@pytest.fixture
def arranged_docstring_urls_workflow_calls_track_mode() -> tuple:
    """Arrange the case below.

    The tracking step must run ``--track`` on the scan step's report, with the token set.

    Returns
    -------
    tuple
        dict_steps, dict_track, as arranged.
    """
    path_workflow = (
        Path(__file__).resolve().parents[2] / ".github" / "workflows" / "docstring-urls.yml"
    )
    _skip_unless(
        path_workflow.is_file(), str_reason="docstring-urls.yml ships only with a GitHub remote"
    )
    dict_workflow = yaml.safe_load(path_workflow.read_text(encoding="utf-8"))
    dict_steps = {
        dict_step["name"]: dict_step
        for dict_job in dict_workflow["jobs"].values()
        for dict_step in dict_job["steps"]
        if "name" in dict_step
    }
    dict_track = dict_steps["Open or Update Tracking Issue"]
    return dict_steps, dict_track


def test_docstring_urls_workflow_calls_track_mode_on_with_run_scan_docstring_urls(
    arranged_docstring_urls_workflow_calls_track_mode: tuple,
) -> None:
    """Docstring urls workflow calls track mode on with run scan docstring urls."""
    dict_steps, _ = arranged_docstring_urls_workflow_calls_track_mode

    assert "docstring_urls_report.txt" in dict_steps["Scan Docstring URLs"]["run"]


def test_docstring_urls_workflow_calls_track_mode_on_the_scan_report_with_run(
    arranged_docstring_urls_workflow_calls_track_mode: tuple,
) -> None:
    """Docstring urls workflow calls track mode on the scan report with run."""
    _, dict_track = arranged_docstring_urls_workflow_calls_track_mode

    assert (
        dict_track["run"] == "bash bin/test_urls_docstrings.sh --track docstring_urls_report.txt"
    )


def test_docstring_urls_workflow_calls_track_mode_on_the_scan_report_with_env(
    arranged_docstring_urls_workflow_calls_track_mode: tuple,
) -> None:
    """Docstring urls workflow calls track mode on the scan report with env."""
    _, dict_track = arranged_docstring_urls_workflow_calls_track_mode

    assert "GH_TOKEN" in dict_track["env"]


@pytest.fixture
def arranged_track_mode_does_not_open_a(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A failed tracker lookup must fail the step, never fall through to ``issue create``.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, list_calls, as arranged.
    """
    cls_result, list_calls = _run_track_mode(
        tmp_path,
        str_report="URL issue (404) in a.py (line 1): u\n",
        str_open="[]",
        bool_fail_list=True,
    )
    return cls_result, list_calls


def test_track_mode_does_not_open_a_duplicate_when_listing_exit_code(
    arranged_track_mode_does_not_open_a: tuple,
) -> None:
    """Track mode does not open a duplicate when listing exit code."""
    cls_result, _ = arranged_track_mode_does_not_open_a

    assert cls_result.returncode != 0


def test_track_mode_does_not_open_a_duplicate_when_listing_with_not_str_call_for_str(
    arranged_track_mode_does_not_open_a: tuple,
) -> None:
    """Track mode does not open a duplicate when listing with not str call for str."""
    _, list_calls = arranged_track_mode_does_not_open_a

    assert not [str_call for str_call in list_calls if str_call.startswith("issue c")]


@pytest.fixture
def arranged_track_mode_fails_when_the_scan(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A report with neither a failure nor the success line must fail, never pass silently.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, list_calls, as arranged.
    """
    cls_result, list_calls = _run_track_mode(
        tmp_path, str_report="curl: not found\n", str_open="[]"
    )
    return cls_result, list_calls


def test_track_mode_fails_when_the_scan_gave_no_verdict_exit_code(
    arranged_track_mode_fails_when_the_scan: tuple,
) -> None:
    """Track mode fails when the scan gave no verdict exit code."""
    cls_result, _ = arranged_track_mode_fails_when_the_scan

    assert cls_result.returncode != 0


def test_track_mode_fails_when_the_scan_gave_no_reporting_produced_no_verdict(
    arranged_track_mode_fails_when_the_scan: tuple,
) -> None:
    """Track mode fails when the scan gave no reporting produced no verdict."""
    cls_result, _ = arranged_track_mode_fails_when_the_scan

    assert "produced no verdict" in cls_result.stdout


def test_track_mode_fails_when_the_scan_gave_no_verdict_with_not_list_calls(
    arranged_track_mode_fails_when_the_scan: tuple,
) -> None:
    """Track mode fails when the scan gave no verdict with not list calls."""
    _, list_calls = arranged_track_mode_fails_when_the_scan

    assert not list_calls


@pytest.fixture
def arranged_track_mode_closes_the_tracker_once(tmp_path: Path) -> tuple:
    """Arrange this case: a clean scan must close every open tracking issue and do nothing else.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, list_calls, as arranged.
    """
    cls_result, list_calls = _run_track_mode(
        tmp_path,
        str_report="All docstring URLs are reachable\n",
        str_open=_STR_OPEN_TRACKERS_NEWEST_FIRST,
    )
    return cls_result, list_calls


def test_track_mode_closes_the_tracker_once_urls_recover_exit_code(
    arranged_track_mode_closes_the_tracker_once: tuple,
) -> None:
    """Track mode closes the tracker once urls recover exit code."""
    cls_result, _ = arranged_track_mode_closes_the_tracker_once

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def test_track_mode_closes_the_tracker_once_urls_recover_checking_calls(
    arranged_track_mode_closes_the_tracker_once: tuple,
) -> None:
    """Track mode closes the tracker once urls recover checking calls."""
    _, list_calls = arranged_track_mode_closes_the_tracker_once

    assert list_calls == [
        "issue close 7 --comment All docstring URLs are reachable again.",
        "issue close 9 --comment All docstring URLs are reachable again.",
    ]


@pytest.fixture
def arranged_track_mode_keeps_closing_after_one(tmp_path: Path) -> tuple:
    """Arrange this case: one failed close must not abort the step or skip the remaining trackers.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, list_calls, as arranged.
    """
    cls_result, list_calls = _run_track_mode(
        tmp_path,
        str_report="All docstring URLs are reachable\n",
        str_open=_STR_OPEN_TRACKERS_NEWEST_FIRST,
        str_fail_close="7",
    )
    return cls_result, list_calls


def test_track_mode_keeps_closing_after_one_close_fails_exit_code(
    arranged_track_mode_keeps_closing_after_one: tuple,
) -> None:
    """Track mode keeps closing after one close fails exit code."""
    cls_result, _ = arranged_track_mode_keeps_closing_after_one

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def test_track_mode_keeps_closing_after_one_close_fails_checking_calls_1(
    arranged_track_mode_keeps_closing_after_one: tuple,
) -> None:
    """Track mode keeps closing after one close fails checking calls 1."""
    _, list_calls = arranged_track_mode_keeps_closing_after_one

    assert list_calls[-1] == "issue close 9 --comment All docstring URLs are reachable again."


@pytest.fixture
def arranged_track_mode_dedupes_to_one_open(tmp_path: Path) -> tuple:
    """Arrange the case below.

    With duplicates open, a failing scan updates the oldest and closes the rest.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, list_calls, as arranged.
    """
    cls_result, list_calls = _run_track_mode(
        tmp_path,
        str_report="URL issue (404) in a.py (line 1): u\n",
        str_open=_STR_OPEN_TRACKERS_NEWEST_FIRST,
    )
    return cls_result, list_calls


def test_track_mode_dedupes_to_one_open_tracker_exit_code(
    arranged_track_mode_dedupes_to_one_open: tuple,
) -> None:
    """Track mode dedupes to one open tracker exit code."""
    cls_result, _ = arranged_track_mode_dedupes_to_one_open

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def test_track_mode_dedupes_to_one_open_tracker_checking_str_call_for_str_call(
    arranged_track_mode_dedupes_to_one_open: tuple,
) -> None:
    """Track mode dedupes to one open tracker checking str call for str call."""
    _, list_calls = arranged_track_mode_dedupes_to_one_open

    assert [str_call for str_call in list_calls if str_call.startswith("issue c")] == [
        "issue comment 7 --body-file docstring_urls_body.md",
        "issue close 9 --reason not planned --comment Duplicate of #7.",
    ]


@pytest.fixture
def arranged_track_mode_dedupe_survives_a_failed(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A failed duplicate close must not abort the step or skip later duplicates.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, list_calls, as arranged.
    """
    cls_result, list_calls = _run_track_mode(
        tmp_path,
        str_report="URL issue (404) in a.py (line 1): u\n",
        str_open='[{"number": 11}, {"number": 9}, {"number": 7}]',
        str_fail_close="9",
    )
    return cls_result, list_calls


def test_track_mode_dedupe_survives_a_failed_close_exit_code(
    arranged_track_mode_dedupe_survives_a_failed: tuple,
) -> None:
    """Track mode dedupe survives a failed close exit code."""
    cls_result, _ = arranged_track_mode_dedupe_survives_a_failed

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


def test_track_mode_dedupe_survives_a_failed_close_checking_calls_1(
    arranged_track_mode_dedupe_survives_a_failed: tuple,
) -> None:
    """Track mode dedupe survives a failed close checking calls 1."""
    _, list_calls = arranged_track_mode_dedupe_survives_a_failed

    assert list_calls[-1] == "issue close 11 --reason not planned --comment Duplicate of #7."


@pytest.mark.skipif(os.name == "nt", reason="the stub interpreter is a POSIX shell script")
def test_poetry_installs_from_the_wheelhouse_without_touching_pypi(tmp_path: Path) -> None:
    """A wheelhouse holding a Poetry wheel is installed ``--no-index``, never from PyPI.

    The stub interpreter logs its argv, so the assertion is on the pip command itself.
    """
    path_bin = tmp_path / "bin"
    _materialise_bin_lib(path_bin)
    path_wheels = tmp_path / "wheels"
    path_wheels.mkdir()
    (path_wheels / "poetry-2.3.3-py3-none-any.whl").write_bytes(b"")
    path_log = tmp_path / "calls.log"
    path_stub = tmp_path / "stub_python"
    path_stub.write_text(f'#!/bin/sh\necho "$@" >> "{path_log}"\n', encoding="utf-8")
    path_stub.chmod(0o755)

    dict_env = dict(os.environ, WHEELHOUSE_WHEELS_DIR=str(path_wheels))
    str_script = (
        f'source "{path_bin}/lib/common.sh"; source "{path_bin}/lib/bootstrap.sh"; '
        f'PROJECT_ROOT="{tmp_path}"; PYTHON="{path_stub}"; '
        'install_poetry_from_wheelhouse "poetry>=2.3.3"'
    )
    cls_run = subprocess.run(  # noqa: S603 - fixed argv
        [shutil.which("bash") or "bash", "-c", str_script],
        env=dict_env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert cls_run.returncode == 0, cls_run.stderr
    str_calls = path_log.read_text(encoding="utf-8")
    assert f"--no-index --find-links={path_wheels} poetry>=2.3.3" in str_calls


@pytest.fixture
def cls_spec_poetry_requirement_excludes_the_path_traversal() -> object:
    """Arrange this case: ``requirements.txt`` must floor Poetry at the GHSA-2599-h6xx-hpxp fix.

    Poetry 1.4.0 through 2.3.2 can write outside the target directory from a crafted wheel.

    Returns
    -------
    object
        cls_spec, as arranged.
    """
    path_req = Path(__file__).resolve().parents[2] / "requirements.txt"
    list_reqs = [
        Requirement(str_line.split(";")[0].strip())
        for str_line in path_req.read_text(encoding="utf-8").splitlines()
        if str_line.strip()
    ]
    return next(cls_req for cls_req in list_reqs if cls_req.name == "poetry").specifier


def test_poetry_requirement_excludes_the_path_traversal_with_cls_spec_contains_2_4(
    cls_spec_poetry_requirement_excludes_the_path_traversal: object,
) -> None:
    """Poetry requirement excludes the path traversal with cls spec contains 2 4."""
    cls_spec = cls_spec_poetry_requirement_excludes_the_path_traversal

    assert cls_spec.contains("2.4.0")


def test_poetry_requirement_excludes_the_path_traversal_with_not_cls_spec_contains_2(
    cls_spec_poetry_requirement_excludes_the_path_traversal: object,
) -> None:
    """Poetry requirement excludes the path traversal with not cls spec contains 2."""
    cls_spec = cls_spec_poetry_requirement_excludes_the_path_traversal

    assert not cls_spec.contains("2.3.2")


@pytest.fixture
def arranged_unparseable_dependency_never_reaches_the_success(tmp_path: Path) -> tuple:
    """Arrange the case below.

    An unsupported dependency makes the pip fallback fail, never report success.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Temporary directory holding a ``pyproject.toml`` with a git dependency.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_result, str_output, as arranged.
    """
    path_lib = Path(__file__).resolve().parents[2] / "bin" / "lib"
    (tmp_path / "pyproject.toml").write_text(
        '[tool.poetry.dependencies]\npython = "^3.10"\n'
        'broken = {git = "https://example.invalid/x.git"}\n',
        encoding="utf-8",
    )
    str_script = (
        f'export PROJECT_ROOT="{tmp_path}" PYTHON="{sys.executable}"; '
        f'source "{path_lib}/common.sh"; source "{path_lib}/bootstrap.sh"; '
        f'source "{path_lib}/pip_fallback.sh"; '
        "pip_fallback_ensure_toml_reader() { return 0; }; "
        f'pip_fallback_install_groups_in_venv "{shutil.which("false") or "false"}" main deps'
    )
    dict_env = dict(os.environ)
    dict_env.pop("_BX_PIP_FALLBACK_LOADED", None)
    dict_env.pop("FORCE_COLOR", None)
    dict_env.pop("CLICOLOR_FORCE", None)
    dict_env.pop("NO_COLOR", None)
    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, "-c", str_script],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=dict_env,
    )
    str_output = cls_result.stdout + cls_result.stderr
    return cls_result, str_output


def test_unparseable_dependency_never_reaches_the_success_message_exit_code(
    arranged_unparseable_dependency_never_reaches_the_success: tuple,
) -> None:
    """Unparseable dependency never reaches the success message exit code."""
    cls_result, _ = arranged_unparseable_dependency_never_reaches_the_success

    assert cls_result.returncode != 0


def test_unparseable_dependency_never_reporting_unsupported_dependency_type_for_pip(
    arranged_unparseable_dependency_never_reaches_the_success: tuple,
) -> None:
    """Unparseable dependency never reporting unsupported dependency type for pip."""
    _, str_output = arranged_unparseable_dependency_never_reaches_the_success

    assert "Unsupported dependency type for pip fallback: broken -> git" in str_output


def test_unparseable_dependency_never_not_reporting_installed_with_pip_fallback(
    arranged_unparseable_dependency_never_reaches_the_success: tuple,
) -> None:
    """Unparseable dependency never not reporting installed with pip fallback."""
    _, str_output = arranged_unparseable_dependency_never_reaches_the_success

    assert "installed with pip fallback" not in str_output


def test_venv_sh_installs_git_hooks_on_both_success_branches() -> None:
    """``venv.sh`` must reach ``precommit.sh`` after the Poetry and the pip-fallback env."""
    str_text = _bin_script("venv.sh").read_text(encoding="utf-8")
    assert str_text.count("\n\t\tinstall_git_hooks\n") == 2


_PATH_MERGE_SCRIPT = next(
    (
        path_candidate
        for path_candidate in (
            _bin_script("git_merge_to_main.sh"),
            Path(__file__).resolve().parents[3] / "common" / "bin" / "git_merge_to_main.sh",
        )
        if path_candidate.exists()
    ),
    None,
)
_STR_MSG_HOOK = (
    "#!/usr/bin/env bash\n"
    'str_title="$(head -n1 "$1")"\n'
    '[ "${#str_title}" -le 72 ] || { echo "T1 title too long"; exit 1; }\n'
    '[ -n "$(sed -n \'3,$p\' "$1" | tr -d \'[:space:]\')" ] || { echo "B6 no body"; exit 1; }\n'
    'awk \'length > 80 { exit 1 }\' "$1" || { echo "B1 line over 80"; exit 1; }\n'
)


def _clean_git_env() -> dict[str, str]:  # complexity-ok: dropping inherited GIT_* needs a filter
    """Return ``os.environ`` without git's own variables and with global config disabled.

    Returns
    -------
    dict[str, str]
        Environment that cannot see the developer's repository, index or global config.
    """
    dict_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    dict_env["GIT_CONFIG_GLOBAL"] = os.devnull
    dict_env["GIT_CONFIG_NOSYSTEM"] = "1"
    return dict_env


def _git_as_tester(path_repo: Path, *tuple_args: str) -> None:
    """Run one git command in ``path_repo`` with a throwaway identity.

    Parameters
    ----------
    path_repo : pathlib.Path
        Repository to run in.
    *tuple_args : str
        Arguments passed to git.
    """
    subprocess.run(  # noqa: S603 - fixed argv
        [_STR_GIT, "-c", "user.name=t", "-c", "user.email=t@t", *tuple_args],
        cwd=path_repo,
        check=True,
        env=_clean_git_env(),
    )


def _merge_repo(path_root: Path, *, str_branch: str, str_hook_name: str, str_hook: str) -> Path:
    """Create a repo on ``main`` plus a committed feature branch, with one hook installed.

    Parameters
    ----------
    path_root : pathlib.Path
        Scratch directory; the repo is created in ``path_root / "repo"``.
    str_branch : str
        Name of the feature branch, left checked out.
    str_hook_name : str
        Hook file name under ``.git/hooks``.
    str_hook : str
        Hook script body.

    Returns
    -------
    pathlib.Path
        The repository directory.
    """
    path_repo = path_root / "repo"
    path_repo.mkdir()
    _git_as_tester(path_repo, "init", "-q", "-b", "main")
    _git_as_tester(path_repo, "commit", "-q", "--allow-empty", "-m", "init")
    _git_as_tester(path_repo, "checkout", "-q", "-b", str_branch)
    _git_as_tester(path_repo, "commit", "-q", "--allow-empty", "-m", "work")
    path_hook = path_repo / ".git" / "hooks" / str_hook_name
    path_hook.write_text(str_hook, encoding="utf-8")
    path_hook.chmod(0o755)
    return path_repo


def _run_merge(path_root: Path, *, path_repo: Path) -> subprocess.CompletedProcess[str]:
    """Run ``git_merge_to_main.sh`` against ``path_repo`` from a staged copy outside it.

    Parameters
    ----------
    path_root : pathlib.Path
        Scratch directory that receives the staged ``bin`` tree.
    path_repo : pathlib.Path
        The repository the script operates on.

    Returns
    -------
    subprocess.CompletedProcess
        The completed run.
    """
    path_bin = path_root / "tools" / "bin"
    path_bin.mkdir(parents=True)
    shutil.copy(_PATH_MERGE_SCRIPT, path_bin / "git_merge_to_main.sh")
    shutil.copytree(_PATH_MERGE_SCRIPT.parent / "lib", path_bin / "lib")
    dict_env = {
        **_clean_git_env(),
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t",
    }
    return subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_bin / "git_merge_to_main.sh"), "main"],
        cwd=path_repo,
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=60,
        env=dict_env,
    )


@pytest.fixture
def arranged_merge_checkpoint_passes_gitlint_for_a(tmp_path: Path) -> tuple:
    """Arrange the case below.

    A 40+ character branch must not push the checkpoint title past 72 or drop its body.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        path_repo, cls_result, as arranged.
    """
    path_repo = _merge_repo(
        tmp_path,
        str_branch="feat/layouts-anbima-integration-with-a-long-name",
        str_hook_name="commit-msg",
        str_hook=_STR_MSG_HOOK,
    )
    cls_result = _run_merge(tmp_path, path_repo=path_repo)
    return path_repo, cls_result


@pytest.mark.skipif(_PATH_MERGE_SCRIPT is None, reason="git_merge_to_main.sh ships offline only")
def test_merge_checkpoint_passes_gitlint_for_a_long_branch_name_exit_code(
    arranged_merge_checkpoint_passes_gitlint_for_a: tuple,
) -> None:
    """Merge checkpoint passes gitlint for a long branch name exit code."""
    _, cls_result = arranged_merge_checkpoint_passes_gitlint_for_a

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr


@pytest.mark.skipif(_PATH_MERGE_SCRIPT is None, reason="git_merge_to_main.sh ships offline only")
def test_merge_checkpoint_passes_gitlint_for_a_with_path_repo_docs_checkpoints_md(
    arranged_merge_checkpoint_passes_gitlint_for_a: tuple,
) -> None:
    """Merge checkpoint passes gitlint for a with path repo docs checkpoints md."""
    path_repo, _ = arranged_merge_checkpoint_passes_gitlint_for_a

    assert (path_repo / "docs" / "checkpoints.md").exists()


@pytest.mark.skipif(_PATH_MERGE_SCRIPT is None, reason="git_merge_to_main.sh ships offline only")
def test_merge_rejected_first_checkpoint_leaves_no_checkpoints_file(tmp_path: Path) -> None:
    """A rejected first-merge checkpoint commit must restore the tree to its pre-run state."""
    path_repo = _merge_repo(
        tmp_path,
        str_branch="feat/x",
        str_hook_name="pre-commit",
        str_hook="#!/usr/bin/env bash\nexit 1\n",
    )

    cls_result = _run_merge(tmp_path, path_repo=path_repo)

    cls_status = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_GIT, "status", "--porcelain"],
        cwd=path_repo,
        capture_output=True,
        encoding="utf-8",
        check=True,
        env=_clean_git_env(),
    )

    assert cls_result.returncode != 0
    assert "Checkpoint commit failed" in cls_result.stdout + cls_result.stderr
    str_actual = cls_status.stdout
    assert isinstance(str_actual, str)
    assert not str_actual


@pytest.fixture
def arranged_wire_corporate_ca_points_tls_at(tmp_path: Path) -> tuple:
    """Arrange the case below.

    The exported TLS variables name a bundle holding the corporate CA and the public ones.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Pytest temporary directory standing in for ``bin/``.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        str_begin, cls_result, as arranged.
    """
    str_begin, str_end = "-----BEGIN CERTIFICATE-----", "-----END CERTIFICATE-----"
    (tmp_path / "corporate_ca.pem").write_text(f"{str_begin}\nAAAA\n{str_end}\n")
    str_code = """
        set -euo pipefail
        source "$1/common.sh"
        source "$1/bootstrap.sh"
        resolve_poetry() { return 1; }
        BIN_DIR="$2" CORPORATE_CA_PEM="$2/corporate_ca.pem" PYTHON="$3"
        wire_corporate_ca >/dev/null
        printf '%s' "$REQUESTS_CA_BUNDLE"
    """
    tuple_tls = ("_CA_BUNDLE", "_CERT", "_CERT_FILE")
    dict_env = {k: v for k, v in os.environ.items() if not k.endswith(tuple_tls)}
    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [
            shutil.which("bash") or "bash",
            "-c",
            str_code,
            "bash",
            str(_bin_script("lib")),
            str(tmp_path),
            sys.executable,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env=dict_env,
    )
    return str_begin, cls_result


@pytest.mark.skipif(os.name == "nt", reason="asserts POSIX paths")
def test_wire_corporate_ca_points_tls_at_the_union_bundle_checking_result_stdout(
    arranged_wire_corporate_ca_points_tls_at: tuple, *, tmp_path: Path
) -> None:
    """Wire corporate ca points tls at the union bundle checking result stdout."""
    _, cls_result = arranged_wire_corporate_ca_points_tls_at

    assert cls_result.stdout == str(tmp_path / "ca_bundle.pem"), cls_result.stderr


@pytest.mark.skipif(os.name == "nt", reason="asserts POSIX paths")
def test_wire_corporate_ca_points_tls_at_the_union_checking_tmp_path_ca_bundle_pem(
    arranged_wire_corporate_ca_points_tls_at: tuple, *, tmp_path: Path
) -> None:
    """Wire corporate ca points tls at the union checking tmp path ca bundle pem."""
    str_begin, _ = arranged_wire_corporate_ca_points_tls_at

    assert (tmp_path / "ca_bundle.pem").read_text().count(str_begin) > 1


@pytest.fixture
def list_hooks_check_urls_hook_selects_files_the() -> list:
    """Arrange the case below.

    The hook must filter on ``.py`` like the script, not on ``types: python``.

    Returns
    -------
    list
        list_hooks, as arranged.
    """
    path_config = Path(__file__).resolve().parents[2] / ".pre-commit-config.yaml"
    _skip_unless(path_config.is_file(), str_reason="no pre-commit config in this tree")
    dict_config = yaml.safe_load(path_config.read_text(encoding="utf-8"))
    return [
        dict_hook
        for dict_repo in dict_config["repos"]
        for dict_hook in dict_repo["hooks"]
        if dict_hook["id"] == "check-urls"
    ]


def test_check_urls_hook_selects_files_the_way_the_script_does_with_one_row(
    list_hooks_check_urls_hook_selects_files_the: list,
) -> None:
    """Check urls hook selects files the way the script does with one row."""
    list_hooks = list_hooks_check_urls_hook_selects_files_the

    assert len(list_hooks) == 1


def test_check_urls_hook_selects_files_the_way_the_script_checking_hooks_0_get_files(
    list_hooks_check_urls_hook_selects_files_the: list,
) -> None:
    """Check urls hook selects files the way the script checking hooks 0 get files."""
    list_hooks = list_hooks_check_urls_hook_selects_files_the

    assert list_hooks[0].get("files") == r"\.py$"


def test_check_urls_hook_selects_files_the_way_the_script_does_checking_types(
    list_hooks_check_urls_hook_selects_files_the: list,
) -> None:
    """Check urls hook selects files the way the script does checking types."""
    list_hooks = list_hooks_check_urls_hook_selects_files_the

    assert "types" not in list_hooks[0]


def test_python_gates_ignore_a_bare_python3_on_path(
    tmp_path: Path, *, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A ``python3`` first on PATH may lack the dependencies the gates import."""
    path_stub = _write(tmp_path / "python3", str_text="#!/bin/sh\nexit 99\n")
    path_stub.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))

    assert _run_py_gate("check_dtypes.py", path_root=tmp_path).returncode != 99


def test_logo_check_reads_src_and_not_data_src(tmp_path: Path) -> None:
    """A later ``data-src`` attribute must not be taken for the image source."""
    path_script = _materialise_gate_tree(tmp_path, str_script="check_logo_sync.sh")
    str_img = 'data-src="missing.png">\n'
    _write(tmp_path / "docs" / "logo.png", str_text="png")
    _write(tmp_path / "README.md", str_text=f'<img src="docs/logo.png" {str_img}')
    _write(tmp_path / "docs" / "index.md", str_text=f'<img src="logo.png" {str_img}')
    _write(tmp_path / "mkdocs.yml", str_text="theme:\n  logo: logo.png\n  favicon: logo.png\n")

    cls_result = subprocess.run(  # noqa: S603 - fixed argv
        [_STR_BASH, str(path_script), str(tmp_path)],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )

    assert cls_result.returncode == 0, cls_result.stdout + cls_result.stderr
