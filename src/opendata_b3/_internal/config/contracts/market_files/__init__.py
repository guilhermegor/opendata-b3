"""Data contracts for the ``market_files`` macro-section."""

from opendata_b3._internal.utils.discovery import discover_exports, is_contract_constant


# Contracts are found on disk (every public module of this section), never listed by hand.
__all__ = discover_exports(__name__, __path__, globals(), is_contract_constant)
