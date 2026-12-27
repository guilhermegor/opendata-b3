"""Unit tests for the PR quality gate's classifier (pure, offline, no network).

Everything above ``main()`` in ``bin/pr_gate.py`` is a pure function precisely so the whole
classification policy is testable with no API access — the autouse network guard in
``tests/conftest.py`` would block a real call anyway.

``bin/`` is not a package, so the module is loaded **by path** via importlib.
"""

import importlib.util
from pathlib import Path
import sys
from types import ModuleType

import pytest


_GATE_PATH = Path(__file__).resolve().parents[2] / "bin" / "pr_gate.py"


def _load_gate() -> ModuleType:
    """Load ``bin/pr_gate.py`` as a module by path.

    Returns
    -------
    ModuleType
        The imported ``pr_gate`` module.
    """
    cls_spec = importlib.util.spec_from_file_location("pr_gate", _GATE_PATH)
    cls_module = importlib.util.module_from_spec(cls_spec)
    sys.modules["pr_gate"] = cls_module
    cls_spec.loader.exec_module(cls_module)
    return cls_module


gate = _load_gate()


@pytest.mark.parametrize(
    ("str_path", "str_expected"),
    [
        ("src/model/loader.py", "src"),
        ("tests/unit/test_x.py", "tests"),
        (".github/workflows/tests.yaml", "ci"),
        ("bin/venv.sh", "ci"),
        ("pyproject.toml", "deps"),
        ("poetry.lock", "deps"),
        ("docs/usage.md", "docs"),
        ("mkdocs.yml", "docs"),
        ("some/unknown/thing.xyz", "other"),
    ],
)
def test_classify_path_maps_each_class(str_path: str, *, str_expected: str) -> None:
    """Each representative path lands in its documented risk class."""
    assert gate.classify_path(str_path) == str_expected


def test_classify_risk_returns_the_most_dangerous_checking_gate_classify_risk_docs_a() -> None:
    """Classify risk returns the most dangerous checking gate classify risk docs a."""
    assert gate.classify_risk(["docs/a.md", "src/x.py"]) == "src"


def test_classify_risk_returns_the_most_dangerous_checking_gate_classify_risk_docs_a_2() -> None:
    """Classify risk returns the most dangerous checking gate classify risk docs a 2."""
    assert gate.classify_risk(["docs/a.md", "tests/test_x.py"]) == "tests"


def test_classify_risk_treats_an_unknown_path_as_checking_gate_classify_risk_docs_a() -> None:
    """Classify risk treats an unknown path as checking gate classify risk docs a."""
    assert gate.classify_risk(["docs/a.md", "weird.bin"]) == "other"


def test_classify_risk_treats_an_unknown_path_checking_gate_classify_risk_weird_bin() -> None:
    """Classify risk treats an unknown path checking gate classify risk weird bin."""
    assert gate.classify_risk(["weird.bin"]) not in gate.AUTO_MERGEABLE


@pytest.mark.parametrize(
    ("int_lines", "str_bucket"),
    [
        (0, "XS"),
        (10, "XS"),
        (11, "S"),
        (50, "S"),
        (51, "M"),
        (200, "M"),
        (201, "L"),
        (500, "L"),
        (501, "XL"),
    ],
)
def test_classify_size_buckets(int_lines: int, *, str_bucket: str) -> None:
    """Changed-line counts fall in the documented buckets, boundaries included."""
    assert gate.classify_size(int_lines) == str_bucket


def test_is_lockfile_only_is_narrow_checking_gate_is_lockfile_only_gate() -> None:
    """Is lockfile only is narrow checking gate is lockfile only gate."""
    assert gate.is_lockfile_only([gate.LOCKFILE]) is True


def test_is_lockfile_only_is_narrow_checking_gate_is_lockfile_only_gate_2() -> None:
    """Is lockfile only is narrow checking gate is lockfile only gate 2."""
    assert gate.is_lockfile_only([gate.LOCKFILE, "pyproject.toml"]) is False


def test_is_lockfile_only_is_narrow_checking_gate_is_lockfile_only_pyproject() -> None:
    """Is lockfile only is narrow checking gate is lockfile only pyproject."""
    assert gate.is_lockfile_only(["pyproject.toml"]) is False


def test_auto_merge_allows_safe_classes_without_a_label_checking_frozenset_deps() -> None:
    """Auto merge allows safe classes without a label checking frozenset deps."""
    assert frozenset({"deps"}) == gate.AUTO_MERGEABLE


def test_auto_merge_allows_safe_classes_without_checking_gate_is_auto_mergeable_deps() -> None:
    """Auto merge allows safe classes without checking gate is auto mergeable deps."""
    assert gate.is_auto_mergeable("deps", str_size="M", list_labels=[]) is True


@pytest.mark.parametrize("str_risk", ["src", "tests", "other", "docs", "ci"])
def test_auto_merge_refuses_dangerous_classes(str_risk: str) -> None:
    """src/tests/other, and docs/ci (review gate not required), may never auto-merge."""
    assert gate.is_auto_mergeable(str_risk, str_size="XS", list_labels=[]) is False


def test_block_label_is_the_opt_out() -> None:
    """The do-not-merge label vetoes an otherwise-eligible PR."""
    assert gate.is_auto_mergeable("deps", str_size="S", list_labels=[gate.BLOCK_LABEL]) is False


def test_xl_veto_applies_to_handwritten_but_is_checking_gate_is_auto_mergeable_deps() -> None:
    """Xl veto applies to handwritten but is checking gate is auto mergeable deps."""
    assert gate.is_auto_mergeable("deps", str_size="XL", list_labels=[]) is False


def test_xl_veto_applies_to_handwritten_but_is_checking_gate_is_auto_mergeable_deps_2() -> None:
    """Xl veto applies to handwritten but is checking gate is auto mergeable deps 2."""
    assert (
        gate.is_auto_mergeable("deps", str_size="XL", list_labels=[], bool_lockfile_only=True)
        is True
    )


def test_gate_state_lets_red_outrank_pending_checking_gate_gate_state_a_failure() -> None:
    """Gate state lets red outrank pending checking gate gate state a failure."""
    assert gate.gate_state({"a": "failure", "b": "pending"}) == "failure"


def test_gate_state_lets_red_outrank_pending_checking_gate_gate_state_a_pending() -> None:
    """Gate state lets red outrank pending checking gate gate state a pending."""
    assert gate.gate_state({"a": "pending", "b": "success"}) == "pending"


def test_gate_state_lets_red_outrank_pending_checking_gate_gate_state_a_success() -> None:
    """Gate state lets red outrank pending checking gate gate state a success."""
    assert gate.gate_state({"a": "success"}) == "success"


@pytest.fixture
def dict_axes_terminality_is_separate_from_display_state() -> dict:
    """Arrange the case below.

    A red-with-pending set is NOT terminal — conflating the two freezes the sticky comment.

    Breaking the poll loop on ``gate_state() != 'pending'`` would stop on the first transient red
    while other checks still run, and nothing re-renders the comment afterwards.

    Returns
    -------
    dict
        dict_axes, as arranged.
    """
    return {"a": "failure", "b": "pending"}


def test_terminality_is_separate_from_display_checking_gate_gate_state_dict_axes(
    dict_axes_terminality_is_separate_from_display_state: dict,
) -> None:
    """Terminality is separate from display checking gate gate state dict axes."""
    dict_axes = dict_axes_terminality_is_separate_from_display_state

    assert gate.gate_state(dict_axes) == "failure"


def test_terminality_is_separate_from_display_checking_gate_axes_are_terminal_dict(
    dict_axes_terminality_is_separate_from_display_state: dict,
) -> None:
    """Terminality is separate from display checking gate axes are terminal dict."""
    dict_axes = dict_axes_terminality_is_separate_from_display_state

    assert gate.axes_are_terminal(dict_axes) is False


@pytest.mark.usefixtures("dict_axes_terminality_is_separate_from_display_state")
def test_terminality_is_separate_from_display_checking_gate_axes_are_terminal_a() -> None:
    """Terminality is separate from display checking gate axes are terminal a."""
    assert gate.axes_are_terminal({"a": "failure", "b": "success"}) is True


def test_axis_with_no_check_run_is_pending_not_failing() -> None:
    """An axis with no check-run yet on this head SHA is awaiting a result, never a failure."""
    dict_axes, _ = gate.collect_axes([], dict_axis_rules={"tests": ("Run Automated Tests",)})
    assert dict_axes["tests"] == "pending"


def test_collect_axes_matches_the_analysis_not_the_umbrella() -> None:
    """CodeQL's umbrella check must not decide the axis — the Analyze runs carry the conclusion."""
    list_runs = [
        {"name": "CodeQL", "status": "in_progress", "conclusion": None},
        {"name": "Analyze (python)", "status": "completed", "conclusion": "success"},
    ]
    dict_axes, _ = gate.collect_axes(list_runs, dict_axis_rules={"code scanning": ("Analyze",)})
    assert dict_axes["code scanning"] == "success"


@pytest.fixture
def arranged_failing_axis_names_its_checks() -> tuple:
    """Arrange the case below.

    A failing axis reports WHICH checks failed — a bare count teaches the reader nothing.

    Returns
    -------
    tuple
        dict_axes, dict_failing, as arranged.
    """
    list_runs = [
        {"name": "Run Automated Tests (ubuntu)", "status": "completed", "conclusion": "failure"}
    ]
    dict_axes, dict_failing = gate.collect_axes(
        list_runs, dict_axis_rules={"tests": ("Run Automated Tests",)}
    )
    return dict_axes, dict_failing


def test_failing_axis_names_its_checks_with_tests(
    arranged_failing_axis_names_its_checks: tuple,
) -> None:
    """Failing axis names its checks with tests."""
    dict_axes, _ = arranged_failing_axis_names_its_checks

    assert dict_axes["tests"] == "failure"


def test_failing_axis_names_its_checks_with_tests_2(
    arranged_failing_axis_names_its_checks: tuple,
) -> None:
    """Failing axis names its checks with tests 2."""
    _, dict_failing = arranged_failing_axis_names_its_checks

    assert dict_failing["tests"] == ["Run Automated Tests (ubuntu)"]


@pytest.fixture
def str_body_render_comment_carries_the_sticky_marker() -> str:
    """Arrange the case below.

    The rendered body carries the hidden marker (so it updates in place) and names failures.

    Returns
    -------
    str
        str_body, as arranged.
    """
    return gate.render_comment(
        "deps",
        str_size="L",
        dict_axes={"tests": "failure"},
        bool_eligible=False,
        dict_failing={"tests": ["Run Automated Tests (ubuntu)"]},
    )


def test_render_comment_carries_the_sticky_marker_and_checking_gate_comment_marker(
    str_body_render_comment_carries_the_sticky_marker: str,
) -> None:
    """Render comment carries the sticky marker and checking gate comment marker."""
    str_body = str_body_render_comment_carries_the_sticky_marker

    assert gate.COMMENT_MARKER in str_body


def test_render_comment_carries_the_sticky_marker_naming_run_automated_tests_ubuntu(
    str_body_render_comment_carries_the_sticky_marker: str,
) -> None:
    """Render comment carries the sticky marker naming run automated tests ubuntu."""
    str_body = str_body_render_comment_carries_the_sticky_marker

    assert "Run Automated Tests (ubuntu)" in str_body


def test_render_comment_carries_the_sticky_marker_and_the_failing_naming_risk(
    str_body_render_comment_carries_the_sticky_marker: str,
) -> None:
    """Render comment carries the sticky marker and the failing naming risk."""
    str_body = str_body_render_comment_carries_the_sticky_marker

    assert "risk:" in str_body


def test_render_comment_carries_the_sticky_marker_and_the_failing_naming_deps(
    str_body_render_comment_carries_the_sticky_marker: str,
) -> None:
    """Render comment carries the sticky marker and the failing naming deps."""
    str_body = str_body_render_comment_carries_the_sticky_marker

    assert "deps" in str_body


def test_axis_with_no_checks_and_no_sentinel_stays_pending() -> None:
    """Absent an explanation, a missing check-run is still 'awaiting a result'."""
    dict_axes, _ = gate.collect_axes([], dict_axis_rules={"code scanning": ("Analyze",)})
    assert dict_axes["code scanning"] == "pending"


def test_completed_sentinel_resolves_an_axis_whose_checks_never_arrive() -> None:
    """A completed umbrella proves the axis's own checks are NOT coming — stop waiting.

    The regression this guards froze the gate on every Dependabot PR: CodeQL posts its umbrella
    check but spawns no ``Analyze (…)`` runs there, so the axis waited forever, the gate timed
    out at ``pending``, and auto-merge was never enabled on a PR it had judged eligible.
    """
    list_runs = [{"name": "CodeQL", "status": "completed", "conclusion": "neutral"}]
    dict_axes, _ = gate.collect_axes(
        list_runs,
        dict_axis_rules={"code scanning": ("Analyze",)},
        dict_absence_sentinels={"code scanning": ("CodeQL",)},
    )
    assert dict_axes["code scanning"] == "success"


def test_an_unfinished_sentinel_does_not_resolve_the_axis() -> None:
    """While the umbrella is still running, its analyses may yet appear — keep waiting."""
    list_runs = [{"name": "CodeQL", "status": "in_progress", "conclusion": None}]
    dict_axes, _ = gate.collect_axes(
        list_runs,
        dict_axis_rules={"code scanning": ("Analyze",)},
        dict_absence_sentinels={"code scanning": ("CodeQL",)},
    )
    assert dict_axes["code scanning"] == "pending"


@pytest.fixture
def arranged_real_analyses_still_win_over_the() -> tuple:
    """Arrange the case below.

    When the analyses DO exist they carry the conclusion — the sentinel is only a fallback.

    Returns
    -------
    tuple
        dict_axes, dict_failing, as arranged.
    """
    list_runs = [
        {"name": "CodeQL", "status": "completed", "conclusion": "neutral"},
        {"name": "Analyze (python)", "status": "completed", "conclusion": "failure"},
    ]
    dict_axes, dict_failing = gate.collect_axes(
        list_runs,
        dict_axis_rules={"code scanning": ("Analyze",)},
        dict_absence_sentinels={"code scanning": ("CodeQL",)},
    )
    return dict_axes, dict_failing


def test_real_analyses_still_win_over_the_sentinel_with_code_scanning(
    arranged_real_analyses_still_win_over_the: tuple,
) -> None:
    """Real analyses still win over the sentinel with code scanning."""
    dict_axes, _ = arranged_real_analyses_still_win_over_the

    assert dict_axes["code scanning"] == "failure"


def test_real_analyses_still_win_over_the_sentinel_with_code_scanning_2(
    arranged_real_analyses_still_win_over_the: tuple,
) -> None:
    """Real analyses still win over the sentinel with code scanning 2."""
    _, dict_failing = arranged_real_analyses_still_win_over_the

    assert dict_failing["code scanning"] == ["Analyze (python)"]


def test_graphql_success_requires_an_checking_gate_graphql_succeeded_data() -> None:
    """Graphql success requires an checking gate graphql succeeded data."""
    assert gate.graphql_succeeded({"data": {"enablePullRequestAutoMerge": {}}}) is True


def test_graphql_success_requires_an_checking_gate_graphql_succeeded_errors_message() -> None:
    """Graphql success requires an checking gate graphql succeeded errors message."""
    assert (
        gate.graphql_succeeded({"errors": [{"message": "Pull request is in clean status"}]})
        is False
    )


def test_graphql_success_requires_an_empty_checking_gate_graphql_succeeded_none() -> None:
    """Graphql success requires an empty checking gate graphql succeeded none."""
    assert gate.graphql_succeeded(None) is False


def test_graphql_success_requires_an_empty_errors_checking_gate_graphql_succeeded() -> None:
    """Graphql success requires an empty errors checking gate graphql succeeded."""
    assert gate.graphql_succeeded({}) is False


def test_completes_an_eligible_green_pr_that_could_not_be_armed() -> None:
    """The no-babysitting case: eligible, green, un-armable → the gate finishes it.

    GitHub refuses to arm auto-merge on an already-mergeable PR, so without this an eligible PR
    whose checks went green BEFORE the gate ran sits open forever. That is not rare — it happens
    on every backfill, every reopen, and every time `do-not-merge` is removed after CI passed.
    """
    assert (
        gate.should_complete_merge(
            True, bool_armed=False, str_gate_state="success", str_mergeable_state="clean"
        )
        is True
    )


def test_never_completes_when_auto_merge_was_armed() -> None:
    """If GitHub is holding the merge, it owns it — the gate must not race it."""
    assert (
        gate.should_complete_merge(
            True, bool_armed=True, str_gate_state="success", str_mergeable_state="clean"
        )
        is False
    )


def test_never_completes_an_ineligible_pr() -> None:
    """src/tests/other are excluded from auto-merge, and the fallback must not smuggle them in."""
    assert (
        gate.should_complete_merge(
            False, bool_armed=False, str_gate_state="success", str_mergeable_state="clean"
        )
        is False
    )


@pytest.mark.parametrize("str_state", ["pending", "failure"])
def test_never_completes_unless_the_gate_itself_sees_success(str_state: str) -> None:
    """A PR whose axes are not all green is never merged, whatever GitHub says.

    This is the belt to `mergeable_state`'s braces: it stops a PR whose required checks have not
    reported at all from being merged just because nothing is currently failing.

    Parameters
    ----------
    str_state : str
        A non-success gate state.
    """
    assert (
        gate.should_complete_merge(
            True, bool_armed=False, str_gate_state=str_state, str_mergeable_state="clean"
        )
        is False
    )


@pytest.mark.parametrize("str_mergeable", ["blocked", "behind", "dirty", "unknown", "unstable"])
def test_only_githubs_own_clean_verdict_authorises_the_merge(str_mergeable: str) -> None:
    """Only `clean` merges — the ruleset decides, never this script's own reading of the checks.

    `unknown` is in this list deliberately: GitHub computes mergeability asynchronously, so a
    freshly-pushed PR reports `unknown` before it settles. Treating that as permission would
    merge on missing information.

    Parameters
    ----------
    str_mergeable : str
        A GitHub mergeable_state that must NOT authorise a merge.
    """
    assert (
        gate.should_complete_merge(
            True, bool_armed=False, str_gate_state="success", str_mergeable_state=str_mergeable
        )
        is False
    )
