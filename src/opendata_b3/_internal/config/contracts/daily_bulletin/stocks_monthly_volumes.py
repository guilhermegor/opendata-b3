"""Data contract — BDI Stocks Monthly Volumes (``AverageChart``).

One row per month, unique on ``RPT_DT``. ``TCKR_SYMB`` equals ``RptDt`` on all 545
rows of 42 answers (2026-10-26 to 2026-12-24), so both are typed as dates. Past
months are dated on day 1; the running month is dated on the session. The average is
in R$ millions, per the table's title.

Layout: **inferred from the live payload**; B3 publishes no document for it (layout approved by
the owner on 2026-12-26). Column names are the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_STOCKS_MONTHLY_VOLUMES = FileContract(
    "BDI Stocks Monthly Volumes",
    "bdi_stocks_monthly_volumes",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "LAST_PRIC",
    ),
    (),
    bool_full_column=True,
)
