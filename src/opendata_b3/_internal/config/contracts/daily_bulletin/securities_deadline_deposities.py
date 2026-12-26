"""Data contract — BDI Securities Deadline Deposities (``DeadlineDepositSecurities``).

One row per name, code and event, unique on (``TCKR_SYMB``, ``CODE``, ``EARNINGS``)
in each of 19 answers with rows (2026-11-27 to 2026-12-24). (``CODE``, ``EARNINGS``)
alone repeats. ``UpdateDate`` arrives as text and was the business day after the
requested session in all 19.

Layout: **inferred from the live payload** (approved by the owner on 2026-12-26). Column names are
the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_SECURITIES_DEADLINE_DEPOSITIES = FileContract(
    "BDI Securities Deadline Deposities",
    "bdi_securities_deadline_deposities",
    (
        "UPDATE_DATE",
        "TCKR_SYMB",
        "CODE",
        "EARNINGS",
    ),
    (),
    bool_full_column=True,
)
