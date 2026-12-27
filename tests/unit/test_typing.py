"""Smoke test: the runtime type-checking engine resolves in the wheel layout."""

import pytest

from opendata_b3._internal.utils.typing import TypeChecker, type_checker


class _Sample(metaclass=TypeChecker):
    """Exercise the metaclass after the ``_internal`` import rewrite."""

    @staticmethod
    def doubled(x: int) -> int:
        """Return ``x`` doubled.

        Parameters
        ----------
        x : int
            A number.

        Returns
        -------
        int
            ``x * 2``.
        """
        return x * 2


def test_engine_imports_after_rewrite() -> None:
    """The rewritten engine imports and runs."""
    int_double_of_the_argument = 10
    assert _Sample.doubled(5) == int_double_of_the_argument


def test_engine_enforces_after_rewrite() -> None:
    """The rewritten engine rejects a wrong-typed argument."""
    with pytest.raises(TypeError):
        _Sample.doubled("five")


@type_checker
def _add(a: int, *, b: int) -> int:
    """Add two ints.

    Parameters
    ----------
    a : int
        First addend.
    b : int
        Second addend.

    Returns
    -------
    int
        The sum.
    """
    return a + b


def test_decorator_keeps_the_function_working() -> None:
    """The decorator lets a well-typed call through."""
    int_sum_of_both_arguments = 3
    assert _add(1, b=2) == int_sum_of_both_arguments


def test_decorator_rejects_wrong_type() -> None:
    """The decorator validates a standalone function's arguments."""
    with pytest.raises(TypeError):
        _add(1, b="two")
