"""Data contract — BDI Swap Flex (``SwapFlex``).

One row per swap and maturity. In 17 answers with rows (2026-11-27 to 2026-12-22),
91 rows: ``TCKR_SYMB`` is ``DI1 x PRE`` or ``DI1 x IAP``, and ``DUE_DATE`` alone
never repeated within a session, which the source does not promise. The table's text
links B3's *Glossário Derivativos de balcão* (version 1, Dez/2023), which does not
define these columns.

Layout: **inferred from the live payload** (approved by the owner on 2026-12-26). Column names are
the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_SWAP_FLEX = FileContract(
    "BDI Swap Flex",
    "bdi_swap_flex",
    (
        "TCKR_SYMB",
        "DUE_DATE",
        "NMBR_BUSINESSES",
        "NATIONAL_VOL",
        "AVRG_DAILY_RATE",
    ),
    (),
    bool_full_column=True,
)
