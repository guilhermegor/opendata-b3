"""Data contracts for the search_trading_session (Pesquisa por Pregão) section.

Mirrors ``src/opendata_b3/search_trading_session/`` one-for-one: a reader
``search_trading_session/<dataset>.py`` has its contract at
``config/contracts/search_trading_session/<dataset>.py``. The section folder already names the
macro-section, so the filename drops any redundant source prefix.

Convention: **one contract per file**, each defining a single ``FileContract`` instance; this
aggregator re-exports them so the parent ``contracts`` package (and callers) import from one place.

The ``instruments_file*`` family all describe the **same** ``IN{yymmdd}.zip`` download read
through different projections: ``INSTRUMENTS_FILE`` spans every instrument type on B3's published
52-column UP2DATA layout, while each ``INSTRUMENTS_FILE_<TYPE>`` covers one ``InstrmInf``
sub-block with that block's complete field list. A few dataset names are long enough that their
fully-qualified module path exceeds the line limit; those imports carry an explicit ``noqa``
rather than shortening a name away from the dataset it migrates.
"""

from opendata_b3._internal.utils.discovery import discover_exports, is_contract_constant


# Contracts are found on disk (every public module of this section), never listed by hand.
__all__ = list(
    discover_exports(
        __name__, iter_path=__path__, dict_namespace=globals(), fn_is_export=is_contract_constant
    )
)
