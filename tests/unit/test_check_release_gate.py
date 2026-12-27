"""Unit tests for ``bin/check_release_gate.py``."""

from importlib import util
from pathlib import Path

import pytest


PATH_GATE = Path(__file__).resolve().parents[2] / "bin" / "check_release_gate.py"
_spec = util.spec_from_file_location("check_release_gate", PATH_GATE)
gate = util.module_from_spec(_spec)
_spec.loader.exec_module(gate)


@pytest.mark.parametrize(
    ("str_new", "str_previous", "bool_expected"),
    [
        ("1.0.0", "0.5.10", True),
        ("1.0.0", "0.0.0", True),
        ("1.0.0rc1", "0.9.0", True),
        ("0.6.0", "0.5.10", False),
        ("1.0.1", "1.0.0", False),
        ("2.0.0", "1.4.0", False),
    ],
)
def test_gate_applies(str_new: str, *, str_previous: str, bool_expected: bool) -> None:
    """Only a 0.x to 1+ jump engages the gate."""
    assert gate.gate_applies(str_new, str_previous=str_previous) is bool_expected


def test_major_of_rejects_garbage() -> None:
    """A version without MAJOR fails loudly."""
    with pytest.raises(ValueError, match="cannot read a MAJOR"):
        gate.major_of("latest")


def test_blocking_filters_prs_labels_and_form() -> None:
    """Pull requests, post-1.0 issues and the Cut 1.0.0 form never block."""
    list_items = [
        {"number": 1, "title": "real", "labels": []},
        {"number": 2, "title": "deferred", "labels": [{"name": "post-1.0"}]},
        {"number": 3, "title": "a pr", "labels": [], "pull_request": {}},
        {"number": 4, "title": "Cut 1.0.0", "labels": []},
    ]
    assert [d["number"] for d in gate.blocking(list_items)] == [1]


def test_a_not_applicable_release_passes(capsys: pytest.CaptureFixture[str]) -> None:
    """A non-1.0 bump passes without reading the API."""
    assert gate.main(["--new-version", "0.6.0", "--previous-version", "0.5.10"]) == 0


def test_a_not_applicable_release_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    """A non-1.0 bump passes without reading the API."""
    gate.main(["--new-version", "0.6.0", "--previous-version", "0.5.10"])
    assert "not applicable" in capsys.readouterr().out


def test_an_open_issue_blocks_the_release(
    monkeypatch: pytest.MonkeyPatch, *, capsys: pytest.CaptureFixture[str]
) -> None:
    """An open unlabeled issue fails the gate and is named."""
    monkeypatch.setattr(
        gate, "fetch_page", lambda *_a, **_k: [{"number": 7, "title": "todo", "labels": []}]
    )
    monkeypatch.setattr(gate, "dead_modules_status", lambda: 0)
    assert gate.main(["--new-version", "1.0.0", "--previous-version", "0.5.10"]) == 1


def test_the_blocking_issue_is_named(
    monkeypatch: pytest.MonkeyPatch, *, capsys: pytest.CaptureFixture[str]
) -> None:
    """An open unlabeled issue fails the gate and is named."""
    monkeypatch.setattr(
        gate, "fetch_page", lambda *_a, **_k: [{"number": 7, "title": "todo", "labels": []}]
    )
    monkeypatch.setattr(gate, "dead_modules_status", lambda: 0)
    gate.main(["--new-version", "1.0.0", "--previous-version", "0.5.10"])
    assert "#7" in capsys.readouterr().err


def test_main_fails_closed_on_api_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unreadable issue list blocks the release."""

    def _boom(*_a: object, **_k: object) -> None:
        raise gate.GateError("down")

    monkeypatch.setattr(gate, "fetch_page", _boom)
    assert gate.main(["--new-version", "1.0.0", "--previous-version", "0.5.10"]) == 1


def test_main_passes_when_all_deferred(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only post-1.0 issues open and no dead modules: the gate passes."""
    monkeypatch.setattr(
        gate,
        "fetch_page",
        lambda *_a, **_k: [{"number": 7, "title": "x", "labels": [{"name": "post-1.0"}]}],
    )
    monkeypatch.setattr(gate, "dead_modules_status", lambda: 0)
    assert gate.main(["--new-version", "1.0.0", "--previous-version", "0.5.10"]) == 0
