"""Data contract — BDI Shares Inves Volum (``SharesInvesVolum``).

Layout: **inferred from the live payload** (19 sessions, 2026-11-27 to 2026-12-23), approved by
the repository owner; B3 publishes no document for this table. Some of B3's field codes name
the wrong thing (``Sales`` holds the purchase share), so the reader renames them after B3's own
column labels. ``REFERENCE_DATE`` comes from the table's text.

This is a **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column in this dataset.
BDI_SHARES_INVES_VOLUM = FileContract(
    "BDI Shares Inves Volum",
    "bdi_shares_inves_volum",
    (
        "INVESTOR_TYPE",
        "PURCHASE_VLM",
        "PURCHASE_PARTICIPATION",
        "SALES_VLM",
        "SALES_PARTICIPATION",
        "REFERENCE_DATE",
    ),
    (),
    bool_full_column=True,
)
