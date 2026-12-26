"""Data contract — BDI Indexes OCHL (``IOPV``).

One row per ETF code (``TCKR_SYMB``, unique in each of 19 sessions, 2026-11-27 to
2026-12-23): opening, minimum, average, maximum and last reference value, and the
oscillation in percent. ``Oscillation`` arrives as text and holds ``=`` or ``-``
in 13 of 1,346 rows, so it stays text.

Layout: **inferred from the live payload**; B3 publishes no document for it (layout approved by
the owner on 2026-12-26). Column names are the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_INDEXES_OCHL = FileContract(
    "BDI Indexes OCHL",
    "bdi_indexes_ochl",
    (
        "TCKR_SYMB",
        "OPENING",
        "MINIMUM",
        "AVERAGE",
        "MAXIMUM",
        "CLOSING",
        "OSCILLATION",
    ),
    (),
    bool_full_column=True,
)
