"""Data contract — BDI Securities Earnings (``ProventionCreditVariable``).

One row per credit. No set of identifying columns is a key: on 2026-12-18 two rows
differ only in ``VALUE``. ``CreditDate`` equals the session on all 917 rows of 19
answers with rows (2026-11-27 to 2026-12-23). ``DateAge`` is null on 59 of them.

Layout: **inferred from the live payload** (approved by the owner on 2026-12-26). Column names are
the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_SECURITIES_EARNINGS = FileContract(
    "BDI Securities Earnings",
    "bdi_securities_earnings",
    (
        "TCKR_SYMB",
        "CODE",
        "EARNINGS_TYPE",
        "DATE_AGE",
        "VALUE",
        "CREDIT_DATE",
    ),
    (),
    bool_full_column=True,
)
