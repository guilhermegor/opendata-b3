"""Data contracts for the platforms (PUMA trading system) section.

Mirrors ``src/opendata_b3/platforms/`` one-for-one: a reader ``platforms/<dataset>.py`` has its
contract at ``config/contracts/platforms/<dataset>.py``. One contract per file; this aggregator
re-exports them so the parent ``contracts`` package imports from one place.
"""

from opendata_b3._internal.utils.discovery import discover_exports, is_contract_constant


# Contracts are found on disk (every public module of this section), never listed by hand.
__all__ = list(
    discover_exports(
        __name__, iter_path=__path__, dict_namespace=globals(), fn_is_export=is_contract_constant
    )
)
