"""Data contracts for the daily_bulletin (BDI) section.

Mirrors ``src/opendata_b3/daily_bulletin/`` one-for-one: a reader
``daily_bulletin/<dataset>.py`` has its contract at
``config/contracts/daily_bulletin/<dataset>.py``. The section folder already names the
macro-section, so the filename drops the redundant ``bdi_`` prefix (``stocks_summary.py``,
not ``bdi_stocks_summary.py``).

Convention: **one contract per file**, each defining a single ``FileContract`` instance; this
aggregator re-exports them so the parent ``contracts`` package (and callers) import from one
place.
"""

from opendata_b3._internal.utils.discovery import discover_exports, is_contract_constant


# Contracts are found on disk (every public module of this section), never listed by hand.
__all__ = list(
    discover_exports(
        __name__, iter_path=__path__, dict_namespace=globals(), fn_is_export=is_contract_constant
    )
)
