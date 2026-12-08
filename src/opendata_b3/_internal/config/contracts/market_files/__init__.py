"""Data contracts for the market_files section.

Mirrors ``src/opendata_b3/market_files/`` one-for-one; one ``FileContract`` per file, re-exported
here so the parent ``contracts`` package imports from one place.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.market_files.consolidated_trades import (
    CONSOLIDATED_TRADES,
)


__all__ = ["CONSOLIDATED_TRADES"]
