"""Data contract — trading hours of the cryptoasset derivatives.

Page: *Cryptoassets*, under Trading hours > Derivatives. The page's own table is the contract; it
has no after-hours (T+1) window, only the extended-hours (T+0) one. A **full-column** contract;
``notes`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_CRYPTO_FUTURES = FileContract(
    "Trading hours — cryptoasset futures",
    "trading_hours_crypto_futures",
    (
        "contract",
        "ticker",
        "regular_opening",
        "regular_closing",
        "order_cancellation_opening",
        "order_cancellation_closing",
        "electronic_call_opening",
        "post_call_cancellation_opening",
        "post_call_cancellation_closing",
        "extended_hours_opening",
        "extended_hours_closing",
        "notes",
    ),
    (),
    bool_full_column=True,
)
