"""Data contract — BDI Shares Inves Volum Monthly (``SharesInvesVolumMonthly``).

Layout: **inferred from the live payload** (19 sessions, 2026-11-27 to 2026-12-23), approved by
the repository owner; B3 publishes no document for this table. The last six source columns are
the header groups of the market columns, null on every row measured. ``REFERENCE_MONTH`` comes
from the table's text.

This is a **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column in this dataset.
BDI_SHARES_INVES_VOLUM_MONTHLY = FileContract(
    "BDI Shares Inves Volum Monthly",
    "bdi_shares_inves_volum_monthly",
    (
        "INVESTOR_TYPE",
        "VISTA_RS",
        "VISTA_PART",
        "TERM_RS",
        "TERM_PART",
        "OPTIONS_RS",
        "OPTIONS_PART",
        "OPTIONS_EXERCISE_RS",
        "OPTIONS_EXERCISE_PART",
        "BLOCK_RS",
        "BLOCK_PART",
        "GENERAL_TOTAL_RS",
        "GENERAL_TOTAL_PART",
        "VISTA",
        "TERM",
        "OPTIONS",
        "OPTIONS_EXERCISE",
        "BLOCK",
        "GENERAL_TOTAL",
        "REFERENCE_MONTH",
    ),
    (),
    bool_full_column=True,
)
