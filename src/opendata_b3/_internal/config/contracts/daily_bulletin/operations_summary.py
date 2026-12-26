"""Data contract — BDI Operations Summary (``StocksOperationSummary``).

One row per line of the bulletin table, keyed by ``TCKR_SYMB`` (a description, with
trailing spaces on many rows), unique in each of 19 sessions (2026-11-27 to
2026-12-23). Rows are published as served, with no total check: the table mixes
parts, subtotals and overlapping index slices.

Layout: **inferred from the live payload**; B3 publishes no document for it (layout approved by
the owner on 2026-12-26). Column names are the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_OPERATIONS_SUMMARY = FileContract(
    "BDI Operations Summary",
    "bdi_operations_summary",
    (
        "TCKR_SYMB",
        "NMBR_TRADES_DAY",
        "THOUSAND_TITLES",
        "PART1",
        "VALUE_IN_THOUSAND",
        "PART2",
        "ORDER_COL",
    ),
    (),
    bool_full_column=True,
)
