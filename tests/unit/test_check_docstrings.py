"""Unit tests for the strict section gate in ``bin/check_docstrings.py``."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest


_PATH_SCRIPT = Path(__file__).resolve().parents[2] / "bin" / "check_docstrings.py"


@pytest.fixture(scope="module")  # fixture-scope-ok: read-only module load, never mutated
def mod_checker() -> ModuleType:
    """Load the checker by path, since ``bin/`` is not a package.

    Returns
    -------
    ModuleType
        The loaded ``check_docstrings`` module.
    """
    spec = importlib.util.spec_from_file_location("check_docstrings", _PATH_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _errors(mod: ModuleType, tmp_path: Path, source: str, *, folder: str = "src") -> int:
    """Write ``source`` under ``tmp_path/folder`` and return the checker's hard-error count.

    Parameters
    ----------
    mod : ModuleType
        The loaded checker.
    tmp_path : pathlib.Path
        Scratch directory.
    source : str
        Python source to check.
    folder : str
        Top-level folder name the file lives in.

    Returns
    -------
    int
        Hard-error count.
    """
    path_file = tmp_path / folder / "mod.py"
    path_file.parent.mkdir()
    path_file.write_text(source, encoding="utf-8")
    return mod.check_file(str(path_file))


_COMPLETE = '''
def _f(x: int) -> int:
    """Double.

    Parameters
    ----------
    x : int
        Input.

    Returns
    -------
    int
        Output.
    """
    return x * 2
'''


def test_check_file_complete_private_function_passes(
    mod_checker: ModuleType, tmp_path: Path
) -> None:
    """A private function with every required section is clean."""
    assert _errors(mod_checker, tmp_path, _COMPLETE) == 0


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('def _f(x: int) -> None:\n    """Do."""\n', 1),
        ('def _f() -> int:\n    """Do."""\n    return 1\n', 1),
        ('def _f(x: int) -> int:\n    """Do."""\n    return x\n', 2),
        ('def _f(n: int):\n    """Do."""\n    yield n\n', 2),
        ("def _f() -> int:\n    return 1\n", 1),
        ("class A:\n    def __init__(self) -> None:\n        pass\n", 1),
        ('class A:\n    def __repr__(self) -> str:\n        return "a"\n', 0),
        (
            'def _f(self_like: int) -> None:\n    """Do.\n\n    Parameters\n    ----------\n'
            '    self_like : int\n        x\n    """\n',
            0,
        ),
    ],
    ids=[
        "missing-parameters",
        "missing-returns",
        "missing-both",
        "missing-yields-and-parameters",
        "no-docstring",
        "init-needs-docstring",
        "other-dunder-exempt",
        "none-return-needs-no-returns",
    ],
)
def test_check_file_src_missing_sections_hard_error(
    mod_checker: ModuleType, tmp_path: Path, source: str, expected: int
) -> None:
    """Missing docstrings or sections in ``src`` count as hard errors."""
    assert _errors(mod_checker, tmp_path, source) == expected


def test_check_file_tests_folder_stays_soft(mod_checker: ModuleType, tmp_path: Path) -> None:
    """The same gaps under ``tests`` are warnings, not errors."""
    source = (
        'def test_x(fixture: int) -> int:\n    """Do."""\n    return 1\n\n\n'
        "def helper():\n    pass\n"
    )
    assert _errors(mod_checker, tmp_path, source, folder="tests") == 0
