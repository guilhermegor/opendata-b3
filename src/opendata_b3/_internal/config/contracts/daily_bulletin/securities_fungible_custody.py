"""Data contract — BDI Securities Fungible Custody (``FugibleCustody``).

One row per subscription right, unique on ``ISIN_RIGHT`` in each of 20 answers
(2026-11-27 to 2026-12-24). The dates arrive as text with a zero time. Each ISIN
field carries the ISIN, a space and a number, as one text.

Layout: **inferred from the live payload**; B3 publishes no document for it (layout approved by
the owner on 2026-12-26). Column names are the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_SECURITIES_FUNGIBLE_CUSTODY = FileContract(
    "BDI Securities Fungible Custody",
    "bdi_securities_fungible_custody",
    (
        "SBSCRPTN_DEADLINE",
        "DEADLINE_ASSGNMNT",
        "TCKR_SYMB",
        "ISIN_ORIGIN",
        "ISIN_RIGHT",
        "ISIN_SBSCRPTN",
    ),
    (),
    bool_full_column=True,
)
