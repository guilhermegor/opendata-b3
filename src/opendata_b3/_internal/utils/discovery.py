"""Build a package's export list from the modules on disk, so adding a module edits no list.

Every section ``__init__.py`` used to carry a hand-written import block and a literal ``__all__``
naming each reader; every new reader appended to both, so any two reader pull requests conflicted.
The helpers here read the section directory instead: a module that exists on disk and defines a
reader is exported, and nothing else is.

The rule for *what counts* is deliberately narrow, because discovery is only safe if it is strict:
a reader is a public class whose name ends in ``Reader`` and that the module itself defines (not
one it imported); a contract is an upper-case :class:`FileContract` constant. Underscore-prefixed
modules are private (the shared bases) and are never scanned. ``tests/unit/test_api_boundary.py``
re-derives the same set independently from the source text and fails on any difference.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, MutableMapping
import importlib
import operator
import pkgutil
from types import ModuleType
from typing import Protocol, runtime_checkable

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.typing import ProtocolTypeCheckerMeta, type_checker


@runtime_checkable
class ExportPredicate(Protocol, metaclass=ProtocolTypeCheckerMeta):
    """The call shape of the predicates :func:`discover_exports` accepts."""

    def __call__(self, str_name: str, *, obj_value: object, mod_source: ModuleType) -> bool:
        """Return whether a module attribute is exported.

        Parameters
        ----------
        str_name : str
            The attribute name.
        obj_value : object
            The attribute value.
        mod_source : types.ModuleType
            The module being scanned.

        Returns
        -------
        bool
            True when the attribute is part of the export list.
        """
        ...


@type_checker
def is_reader_class(str_name: str, *, obj_value: object, mod_source: ModuleType) -> bool:
    """Return whether a module attribute is a public reader defined by that module.

    Parameters
    ----------
    str_name : str
        The attribute name.
    obj_value : object
        The attribute value.
    mod_source : types.ModuleType
        The module being scanned.

    Returns
    -------
    bool
        True for a class named ``*Reader`` (no leading underscore) defined in ``mod_source``.
    """
    return (
        isinstance(obj_value, type)
        and str_name.endswith("Reader")
        and not str_name.startswith("_")
        and obj_value.__module__ == mod_source.__name__
    )


@type_checker
def is_contract_constant(str_name: str, *, obj_value: object, mod_source: ModuleType) -> bool:
    """Return whether a module attribute is a public contract constant.

    Parameters
    ----------
    str_name : str
        The attribute name.
    obj_value : object
        The attribute value.
    mod_source : types.ModuleType
        The module being scanned (unused; kept so the signature matches :func:`is_reader_class`).

    Returns
    -------
    bool
        True for an upper-case, non-underscore :class:`FileContract` instance.
    """
    return (
        isinstance(obj_value, FileContract) and str_name.isupper() and not str_name.startswith("_")
    )


@type_checker
def _public_modules(iter_path: Iterable[str]) -> Iterator[pkgutil.ModuleInfo]:
    """Iterate the direct modules of a package that are not private.

    Parameters
    ----------
    iter_path : iterable of str
        The package's ``__path__``.

    Returns
    -------
    collections.abc.Iterator of pkgutil.ModuleInfo
        The modules whose name does not start with an underscore.
    """
    return (
        info_module
        for info_module in pkgutil.iter_modules(iter_path)
        if not info_module.name.startswith("_")
    )


@type_checker
def _module_exports(mod_source: ModuleType, *, fn_is_export: ExportPredicate) -> dict[str, object]:
    """Return the names of one module that the predicate accepts.

    Parameters
    ----------
    mod_source : types.ModuleType
        The imported module.
    fn_is_export : ExportPredicate
        Which names count.

    Returns
    -------
    dict of {str: object}
        Name to object, in the module's own order.
    """
    return {
        str_name: obj_value
        for str_name, obj_value in vars(mod_source).items()
        if fn_is_export(str_name, obj_value=obj_value, mod_source=mod_source)
    }


@type_checker
def discover_exports(
    str_package: str,
    *,
    iter_path: Iterable[str],
    dict_namespace: MutableMapping[str, object],
    fn_is_export: ExportPredicate = is_reader_class,
) -> list[str]:
    """Import every public module of a package and export what ``fn_is_export`` accepts.

    The matching attributes are copied into ``dict_namespace`` (the package's ``globals()``), so
    ``from <package> import Name`` works exactly as it did with the hand-written import block.

    Parameters
    ----------
    str_package : str
        The package's dotted name (``__name__`` in its ``__init__``).
    iter_path : iterable of str
        The package's ``__path__``.
    dict_namespace : MutableMapping
        The package namespace to populate (``globals()``).
    fn_is_export : ExportPredicate, optional
        Predicate ``(name, value, module) -> bool``; defaults to :func:`is_reader_class`.

    Returns
    -------
    list of str
        The sorted exported names, ready to assign to ``__all__``.
    """
    set_names: set[str] = set()
    for info_module in _public_modules(iter_path):
        mod_source = importlib.import_module(f"{str_package}.{info_module.name}")
        dict_found = _module_exports(mod_source, fn_is_export=fn_is_export)
        dict_namespace.update(dict_found)
        set_names.update(dict_found)
    return sorted(set_names)


@type_checker
def reexport_subpackages(
    str_package: str,
    *,
    iter_path: Iterable[str],
    dict_namespace: MutableMapping[str, object],
) -> list[str]:
    """Re-export, upward, everything each public subpackage lists in its own ``__all__``.

    Parameters
    ----------
    str_package : str
        The aggregating package's dotted name.
    iter_path : iterable of str
        Its ``__path__``.
    dict_namespace : MutableMapping
        Its namespace (``globals()``).

    Returns
    -------
    list of str
        The sorted re-exported names.
    """
    set_names: set[str] = set()
    for info_module in filter(operator.attrgetter("ispkg"), _public_modules(iter_path)):
        mod_section = importlib.import_module(f"{str_package}.{info_module.name}")
        dict_namespace.update(
            {str_name: getattr(mod_section, str_name) for str_name in mod_section.__all__}
        )
        set_names.update(mod_section.__all__)
    return sorted(set_names)
