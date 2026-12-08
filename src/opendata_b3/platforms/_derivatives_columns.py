"""Column declarations shared by the derivatives trading-hours tables.

Four of the derivatives pages (foreign exchange, indices, interest rates, and — without the
after-hours window — cryptoassets) publish the same two-level header; declaring it once keeps the
readers one-liners and the header check identical. Each pair is ``(column name, header path)``.
"""

from __future__ import annotations


_KEYS: tuple[tuple[str, str | None], ...] = (("contract", "Contract"), ("ticker", "Ticker"))

# Up to and including the extended-hours (T+0) window.
_THROUGH_EXTENDED: tuple[tuple[str, str | None], ...] = (
    *_KEYS,
    ("regular_opening", "Regular hours / Opening"),
    ("regular_closing", "Regular hours / Closing"),
    ("order_cancellation_opening", "Order cancellation / Opening"),
    ("order_cancellation_closing", "Order cancellation / Closing"),
    ("electronic_call_opening", "Electronic call / Opening"),
    ("post_call_cancellation_opening", "Order cancellation / Opening"),
    ("post_call_cancellation_closing", "Order cancellation / Closing"),
    ("extended_hours_opening", "Extended hours (T+0) / Opening"),
    ("extended_hours_closing", "Extended hours (T+0) / Closing"),
)

# Cryptoassets stop at the extended-hours window; every other layout adds after-hours (T+1).
CRYPTO_COLUMNS: tuple[tuple[str, str | None], ...] = _THROUGH_EXTENDED
DERIVATIVES_COLUMNS: tuple[tuple[str, str | None], ...] = (
    *_THROUGH_EXTENDED,
    ("after_hours_opening", "After-hours (T+1) / Opening"),
    ("after_hours_closing", "After-hours (T+1) / Closing"),
)
