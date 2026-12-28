"""The types that public signatures name are public too."""

import importlib
import inspect
import pkgutil
import typing

import pytest

import opendata_b3
from opendata_b3 import config


_LIST_SECTIONS = [
    importlib.import_module(f"opendata_b3.{info_module.name}")
    for info_module in pkgutil.iter_modules(opendata_b3.__path__)
    if info_module.ispkg and not info_module.name.startswith("_")
]
_LIST_READERS = [
    getattr(mod_section, str_name)
    for mod_section in _LIST_SECTIONS
    for str_name in mod_section.__all__
    if inspect.isclass(getattr(mod_section, str_name))
]


def _named_types(obj_hint: object) -> set[type]:
    """Return the classes an annotation names, inside unions and containers too.

    Parameters
    ----------
    obj_hint : object
        A resolved annotation.

    Returns
    -------
    set of type
        The classes.
    """
    set_inner = {
        cls_type for obj_arg in typing.get_args(obj_hint) for cls_type in _named_types(obj_arg)
    }
    return set_inner | ({obj_hint} if inspect.isclass(obj_hint) else set())


def test_there_are_readers_to_check() -> None:
    """An empty list would make the test below pass without a case."""
    assert _LIST_READERS


@pytest.mark.parametrize("cls_reader", _LIST_READERS, ids=lambda cls_reader: cls_reader.__name__)
def test_a_reader_is_configured_with_public_types_only(cls_reader: type) -> None:
    """A user can build every argument without importing from ``_internal``."""
    dict_hints = typing.get_type_hints(cls_reader.__init__)
    set_private = {
        cls_type
        for obj_hint in dict_hints.values()
        for cls_type in _named_types(obj_hint)
        if cls_type.__module__.startswith("opendata_b3._internal")
    }

    assert set_private <= {getattr(config, str_name) for str_name in config.__all__}


@pytest.mark.parametrize("cls_reader", _LIST_READERS, ids=lambda cls_reader: cls_reader.__name__)
def test_a_reader_accepts_a_retry_policy(cls_reader: type) -> None:
    """``cls_retry_policy`` is an optional keyword-only argument of every reader."""
    cls_param = inspect.signature(cls_reader).parameters["cls_retry_policy"]

    assert (cls_param.kind, cls_param.default) == (inspect.Parameter.KEYWORD_ONLY, None)
