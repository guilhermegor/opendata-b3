"""Unit tests for the retry-with-backoff decorator and its strategy schedules.

Waits are captured by monkeypatching ``time.sleep`` so the assertions run instantly and
verify the exact backoff schedule per strategy — never a real sleep.
"""

from __future__ import annotations

import contextlib
import itertools

from _fakes import raising
import pytest

from opendata_b3._internal.utils.retry import RetryPolicy, call_with_backoff, retry_with_backoff
from opendata_b3._internal.utils.retry._schedule import _compute_backoff_wait


class _Flaky:
    """Callable that raises ``OSError`` a fixed number of times, then returns a sentinel."""

    def __init__(self, int_failures: int) -> None:
        self.iter_outcomes = itertools.chain(
            itertools.repeat(raising(OSError("transient")), int_failures),
            itertools.repeat(lambda: "ok"),
        )
        self.int_calls = 0

    def __call__(self) -> str:
        self.int_calls += 1
        return next(self.iter_outcomes)()


@pytest.fixture
def list_waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Capture every ``time.sleep`` duration the decorator requests, without sleeping."""
    list_captured: list[float] = []
    monkeypatch.setattr(
        "opendata_b3._internal.utils.retry.backoff.time.sleep",
        list_captured.append,
    )
    return list_captured


@pytest.fixture
def str_result_exponential_is_the_default_schedule(list_waits: list[float]) -> str:
    """Arrange this case: default strategy doubles the wait each retry: base, base*factor, ...

    Parameters
    ----------
    list_waits : list[float]
        Input of the arrangement.

    Returns
    -------
    str
        str_result, as arranged.
    """
    fn = retry_with_backoff(int_max_attempts=4, float_base_wait_s=1.0, float_factor=2.0)(
        _Flaky(int_failures=3)
    )
    return fn()


def test_exponential_returns_the_result_after_retries(
    str_result_exponential_is_the_default_schedule: str,
) -> None:
    """Exponential returns the result after retries."""
    str_result = str_result_exponential_is_the_default_schedule

    assert str_result == "ok"


@pytest.mark.usefixtures("str_result_exponential_is_the_default_schedule")
def test_exponential_doubles_each_wait(list_waits: list[float]) -> None:
    """Exponential doubles each wait."""
    assert list_waits == [1.0, 2.0, 4.0]


@pytest.fixture
def str_result_linear_grows_by_base_each_retry(list_waits: list[float]) -> str:
    """Arrange this case: linear strategy waits base * attempt: base, 2*base, 3*base.

    Parameters
    ----------
    list_waits : list[float]
        Input of the arrangement.

    Returns
    -------
    str
        str_result, as arranged.
    """
    fn = retry_with_backoff(int_max_attempts=4, float_base_wait_s=1.0, str_strategy="linear")(
        _Flaky(int_failures=3)
    )
    return fn()


def test_linear_returns_the_result_after_retries(
    str_result_linear_grows_by_base_each_retry: str,
) -> None:
    """Linear returns the result after retries."""
    str_result = str_result_linear_grows_by_base_each_retry

    assert str_result == "ok"


@pytest.mark.usefixtures("str_result_linear_grows_by_base_each_retry")
def test_linear_grows_each_wait_by_the_base(list_waits: list[float]) -> None:
    """Linear grows each wait by the base."""
    assert list_waits == [1.0, 2.0, 3.0]


@pytest.fixture
def str_result_constant_keeps_the_wait_fixed(list_waits: list[float]) -> str:
    """Arrange this case: constant strategy waits base every time, regardless of attempt.

    Parameters
    ----------
    list_waits : list[float]
        Input of the arrangement.

    Returns
    -------
    str
        str_result, as arranged.
    """
    fn = retry_with_backoff(int_max_attempts=4, float_base_wait_s=1.5, str_strategy="constant")(
        _Flaky(int_failures=3)
    )
    return fn()


def test_constant_returns_the_result_after_retries(
    str_result_constant_keeps_the_wait_fixed: str,
) -> None:
    """Constant returns the result after retries."""
    str_result = str_result_constant_keeps_the_wait_fixed

    assert str_result == "ok"


@pytest.mark.usefixtures("str_result_constant_keeps_the_wait_fixed")
def test_constant_keeps_every_wait_equal(list_waits: list[float]) -> None:
    """Constant keeps every wait equal."""
    assert list_waits == [1.5, 1.5, 1.5]


@pytest.fixture
def str_result_max_wait_caps_the_exponential_schedule(list_waits: list[float]) -> str:
    """Arrange the case below.

    An exponential schedule is clamped to float_max_wait_s once it would exceed it.

    Parameters
    ----------
    list_waits : list[float]
        Input of the arrangement.

    Returns
    -------
    str
        str_result, as arranged.
    """
    fn = retry_with_backoff(
        int_max_attempts=5, float_base_wait_s=1.0, float_factor=2.0, float_max_wait_s=3.0
    )(_Flaky(int_failures=4))
    return fn()


def test_a_capped_schedule_returns_the_result_after_retries(
    str_result_max_wait_caps_the_exponential_schedule: str,
) -> None:
    """A capped schedule returns the result after retries."""
    str_result = str_result_max_wait_caps_the_exponential_schedule

    assert str_result == "ok"


@pytest.mark.usefixtures("str_result_max_wait_caps_the_exponential_schedule")
def test_a_capped_schedule_stops_growing_at_the_maximum(list_waits: list[float]) -> None:
    """A capped schedule stops growing at the maximum."""
    assert list_waits == [1.0, 2.0, 3.0, 3.0]


def test_non_transient_exception_propagates(list_waits: list[float]) -> None:
    """An exception outside tuple_exceptions propagates."""
    fn = retry_with_backoff(int_max_attempts=3, tuple_exceptions=(OSError,))(
        raising(ValueError("permanent"))
    )

    with pytest.raises(ValueError, match="permanent"):
        fn()


def test_non_transient_exception_is_not_retried(list_waits: list[float]) -> None:
    """It fails on the first attempt, with no wait."""
    fn = retry_with_backoff(int_max_attempts=3, tuple_exceptions=(OSError,))(
        raising(ValueError("permanent"))
    )

    with contextlib.suppress(ValueError):
        fn()

    assert list_waits == []


def test_exhausted_attempts_reraise_the_last_error(list_waits: list[float]) -> None:
    """When every attempt fails, the final transient exception is re-raised."""
    fn = retry_with_backoff(int_max_attempts=2, float_base_wait_s=0.5)(_Flaky(int_failures=5))

    with pytest.raises(OSError, match="transient"):
        fn()


def test_exhausted_attempts_wait_between_attempts(list_waits: list[float]) -> None:
    """Two attempts wait once."""
    fn = retry_with_backoff(int_max_attempts=2, float_base_wait_s=0.5)(_Flaky(int_failures=5))

    with contextlib.suppress(OSError):
        fn()

    assert list_waits == [0.5]


def test_invalid_max_attempts_rejected() -> None:
    """A max-attempts below 1 is a configuration error, raised at decoration time."""
    with pytest.raises(ValueError, match="int_max_attempts must be >= 1"):
        retry_with_backoff(int_max_attempts=0)


def test_unknown_strategy_rejected() -> None:
    """An unknown strategy name is a configuration error, raised at decoration time."""
    with pytest.raises(ValueError, match="str_strategy must be one of"):
        retry_with_backoff(str_strategy="fibonacci")


def test_an_uncapped_exponential_wait_keeps_growing() -> None:
    """An uncapped exponential wait keeps growing."""
    float_third_wait_of_the_exponential_schedule = 18.0
    assert (
        _compute_backoff_wait(
            "exponential",
            float_base_wait_s=2.0,
            float_factor=3.0,
            int_attempt=3,
            float_max_wait_s=None,
        )
        == float_third_wait_of_the_exponential_schedule
    )


def test_an_uncapped_linear_wait_keeps_growing() -> None:
    """An uncapped linear wait keeps growing."""
    float_third_wait_of_the_linear_schedule = 6.0
    assert (
        _compute_backoff_wait(
            "linear", float_base_wait_s=2.0, float_factor=3.0, int_attempt=3, float_max_wait_s=None
        )
        == float_third_wait_of_the_linear_schedule
    )


def test_an_uncapped_constant_wait_stays_at_the_base() -> None:
    """An uncapped constant wait stays at the base."""
    float_base_wait_of_the_constant_schedule = 2.0
    assert (
        _compute_backoff_wait(
            "constant",
            float_base_wait_s=2.0,
            float_factor=3.0,
            int_attempt=3,
            float_max_wait_s=None,
        )
        == float_base_wait_of_the_constant_schedule
    )


def test_retry_policy_rejects_bad_attempts() -> None:
    """A RetryPolicy with < 1 attempt fails fast at construction, not mid-retry."""
    with pytest.raises(ValueError, match="int_max_attempts must be >= 1"):
        RetryPolicy(int_max_attempts=0)


def test_retry_policy_rejects_unknown_strategy() -> None:
    """A RetryPolicy with an unknown strategy fails fast at construction."""
    with pytest.raises(ValueError, match="str_strategy must be one of"):
        RetryPolicy(str_strategy="fibonacci")


@pytest.fixture
def arranged_call_with_backoff_retries_then_succeeds(list_waits: list[float]) -> tuple:
    """Arrange the case below.

    The imperative executor retries a transient failure and returns fn's result.

    Parameters
    ----------
    list_waits : list[float]
        Input of the arrangement.

    Returns
    -------
    tuple
        cls_flaky, str_result, as arranged.
    """
    cls_flaky = _Flaky(int_failures=2)
    cls_policy = RetryPolicy(int_max_attempts=4, float_base_wait_s=1.0, str_strategy="linear")
    str_result = call_with_backoff(cls_flaky, cls_policy=cls_policy)
    return cls_flaky, str_result


def test_call_with_backoff_returns_the_result_after_retries(
    arranged_call_with_backoff_retries_then_succeeds: tuple,
) -> None:
    """Call with backoff returns the result after retries."""
    _, str_result = arranged_call_with_backoff_retries_then_succeeds

    assert str_result == "ok"


def test_call_with_backoff_calls_until_it_succeeds(
    arranged_call_with_backoff_retries_then_succeeds: tuple,
) -> None:
    """Call with backoff calls until it succeeds."""
    cls_flaky, _ = arranged_call_with_backoff_retries_then_succeeds

    int_two_failures_and_the_success = 3
    assert cls_flaky.int_calls == int_two_failures_and_the_success


@pytest.mark.usefixtures("arranged_call_with_backoff_retries_then_succeeds")
def test_call_with_backoff_follows_the_policy_schedule(list_waits: list[float]) -> None:
    """Call with backoff follows the policy schedule."""
    assert list_waits == [1.0, 2.0]


def test_call_with_backoff_reraises_when_exhausted(list_waits: list[float]) -> None:
    """When every attempt fails, the final transient exception propagates."""
    cls_policy = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.5)

    with pytest.raises(OSError, match="transient"):
        call_with_backoff(_Flaky(int_failures=9), cls_policy=cls_policy)


def test_call_waits_is_0_5(list_waits: list[float]) -> None:
    """The exhausted policy waited once."""
    cls_policy = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.5)
    with contextlib.suppress(OSError):
        call_with_backoff(_Flaky(int_failures=9), cls_policy=cls_policy)
    assert list_waits == [0.5]


@pytest.mark.parametrize(
    "dict_kwargs",
    [
        {"float_base_wait_s": -1.0},
        {"float_factor": -2.0},
        {"float_max_wait_s": -0.5},
        {"float_base_wait_s": float("inf")},
        {"float_base_wait_s": float("nan")},
    ],
)
def test_policy_rejects_a_wait_time_sleep_cannot_accept(dict_kwargs: dict) -> None:
    """A wait that would crash the retry loop is refused at construction instead."""
    with pytest.raises(ValueError, match="finite and >= 0"):
        RetryPolicy(**dict_kwargs)


@pytest.fixture
def str_result_zero_wait_retries_without_pausing(list_waits: list[float]) -> str:
    """Arrange this case: zero is a valid wait, and ``float_max_wait_s=None`` stays uncapped.

    Parameters
    ----------
    list_waits : list[float]
        Input of the arrangement.

    Returns
    -------
    str
        str_result, as arranged.
    """
    cls_policy = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.0, float_max_wait_s=None)
    return call_with_backoff(_Flaky(int_failures=1), cls_policy=cls_policy)


def test_a_zero_wait_policy_returns_the_result(
    str_result_zero_wait_retries_without_pausing: str,
) -> None:
    """A zero wait policy returns the result."""
    str_result = str_result_zero_wait_retries_without_pausing

    assert str_result == "ok"


@pytest.mark.usefixtures("str_result_zero_wait_retries_without_pausing")
def test_a_zero_wait_policy_sleeps_for_zero_seconds(list_waits: list[float]) -> None:
    """A zero wait policy sleeps for zero seconds."""
    assert list_waits == [0.0]
