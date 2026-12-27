"""Unit tests for ``bin/lib/verify_venv_imports.py``: a partial import failure is not silent."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest


_SCRIPT = Path(__file__).resolve().parents[2] / "bin" / "lib" / "verify_venv_imports.py"


@pytest.fixture
def verifier(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Load the script with a distribution that records one good and one broken module.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Replaces the metadata lookup.

    Returns
    -------
    ModuleType
        The loaded script.
    """
    cls_spec = importlib.util.spec_from_file_location("verify_venv_imports", _SCRIPT)
    cls_module = importlib.util.module_from_spec(cls_spec)
    cls_spec.loader.exec_module(cls_module)
    monkeypatch.setattr(
        cls_module, "top_level_imports", lambda _: ["json", "module_that_does_not_exist"]
    )
    return cls_module


def test_one_working_module_is_enough_to_pass(verifier: ModuleType) -> None:
    """A name that never imports on its own does not reject an installed distribution."""
    assert verifier.check_requirement("somepkg>=1") is None


def test_a_broken_module_beside_a_working_one_is_named(
    verifier: ModuleType, *, capsys: pytest.CaptureFixture[str]
) -> None:
    """The failing module is printed, so a needed one is not discovered only at runtime."""
    verifier.check_requirement("somepkg>=1")

    assert "module_that_does_not_exist" in capsys.readouterr().err
