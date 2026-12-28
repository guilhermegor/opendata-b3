"""Data contracts for the ``market_files`` macro-section."""

from opendata_b3._internal.utils.discovery import discover_exports, is_contract_constant


__all__ = list(
    discover_exports(
        __name__, iter_path=__path__, dict_namespace=globals(), fn_is_export=is_contract_constant
    )
)
