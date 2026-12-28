"""BDI consolidated trades — B3's *Negociação consolidada* of over-the-counter fixed income.

Reads B3's ``ConsolidatedRecords`` table from the Boletim Diário do Pregão: one row per
instrument, settlement date and trade classification for a trading session, with the traded
quantity, the price range, the reference price and the financial volume.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiConsolidatedRecordsReader

    df = BdiConsolidatedRecordsReader(date(2026, 12, 4)).read()
"""

from __future__ import annotations

from decimal import Decimal

import pandas as pd

from opendata_b3._internal.config.contracts.daily_bulletin.consolidated_records import (
    BDI_CONSOLIDATED_RECORDS,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


_SCALE = Decimal(10) ** 8
_TOLERANCE = Decimal("0.000001")


@type_checker
def correct_maximum(
    dec_min: Decimal | None, *, dec_avg: Decimal | None, dec_max: Decimal | None
) -> Decimal | None:
    """Return the maximum price with B3's lost decimal point restored, or ``None``.

    Parameters
    ----------
    dec_min, dec_avg, dec_max : decimal.Decimal or None
        The row's minimum, average and maximum price as sent.

    Returns
    -------
    decimal.Decimal or None
        ``dec_max / 10^8`` when that is still at least ``dec_min``, else ``dec_max``; ``None``
        when an input is missing, zero or negative, or the result breaks
        ``dec_min <= dec_avg <= result`` (``dec_avg`` within a 0.000001 tolerance).
    """
    if (
        dec_min is None
        or dec_avg is None
        or dec_max is None
        or min(dec_min, dec_avg, dec_max) <= 0
    ):
        return None
    dec_fixed = dec_max / _SCALE if dec_max / _SCALE >= dec_min else dec_max
    bool_holds = dec_min - _TOLERANCE <= dec_avg <= dec_fixed + _TOLERANCE
    return dec_fixed if bool_holds and dec_min <= dec_fixed else None


class BdiConsolidatedRecordsReader(_BaseBdiReader):
    """Reader for the BDI consolidated trades (``ConsolidatedRecords``).

    Paginated, and large: 230 pages of 1 000 rows (229 810 rows) on 2026-12-04, so
    ``int_max_pages`` is ``None`` and the read runs until the first empty page. ``str_sort``
    is essential, not a nicety: without it, B3's order is unstable between requests and that
    session read back 229 810 rows of which only 207 531 were distinct. The glossary groups
    the table by *Código IF*, *Data Liquidação* and *Classificação do Negócio*, and that triple
    is unique per row (229 810 distinct on the same session).

    The 17 columns are taken from a **live** response, reconciled against B3's *Negociação
    consolidada (Balcão)* glossary (15/12/2025). ``RPT_DT`` is the hidden report date.

    ``MAXIMUM`` is **corrected**; ``MAXIMUM_RAW`` keeps what B3 sent. On some rows B3 loses the
    decimal point of the maximum price, sending it 10^8 times too large, while other rows of the
    same session are right (2025-12-16, 2026-03-10 and 2026-12-03 mix both; 2025-09-10 had none).
    The fix is per row and by magnitude: if ``MAXIMUM / 10^8 >= MINIMUM`` the row is scaled and
    divided by 10^8 (exact, no rounding), otherwise kept. The result must satisfy
    ``MINIMUM <= AVERAGE <= MAXIMUM`` (``AVERAGE`` carries 6 decimals on scaled rows, hence a
    tolerance of 0.000001); a row that does not close, or has a missing, zero or negative input,
    gets a null ``MAXIMUM``. ``CLOSING`` is not used: it is legitimately outside the range on
    many rows. If B3 fixes the source, right values pass through unchanged.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : None
        Read until the source returns an empty page.
    str_sort : str
        Sort sent as ``?sort=``; the glossary's grouping triple identifies one row.
    list_date_cols : tuple of str
        Report date, trade date and settlement date arrive as ISO timestamps and are coerced
        to :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        Explicit types for every non-date, non-decimal column. ``NUMBER_OF_TRADES`` is a
        nullable ``Int64`` (null on the rows B3 sends without it). ``OSC`` stays text because
        the source sends ``"-"`` on some rows.
    list_decimal_cols : tuple of str
        Quantity, prices and volume, kept as exact :class:`decimal.Decimal` at the source's
        own scale. ``MAXIMUM_RAW`` is added after the read.
    """

    str_source_key = "bdi_consolidated_records"
    str_endpoint = "ConsolidatedRecords"
    cls_contract = BDI_CONSOLIDATED_RECORDS
    int_max_pages = None
    str_sort = "TckrSymb,SettlementDt,BusinessClass"
    list_date_cols = ("RPT_DT", "TRADE_DATE", "SETTLEMENT_DT")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "INSTRUMENT_CODE": "str",
        "ISIN": "str",
        "ISSUER": "str",
        "NUMBER_OF_TRADES": "Int64",
        "BUSINESS_CLASS": "str",
        "OSC": "str",
    }
    list_decimal_cols = (
        "QUANTITY",
        "MINIMUM",
        "AVERAGE",
        "MAXIMUM",
        "CLOSING",
        "REFERENCE_PRICE",
        "VOLUME",
    )

    def read(self) -> pd.DataFrame:
        """Read the table, then correct ``MAXIMUM`` and keep the sent value in ``MAXIMUM_RAW``.

        Returns
        -------
        pd.DataFrame
            The base's typed, provenance-stamped frame with ``MAXIMUM_RAW`` inserted before
            ``MAXIMUM``.
        """
        df_out = super().read()
        ser_raw = df_out["MAXIMUM"]
        df_out["MAXIMUM"] = [
            correct_maximum(dec_min, dec_avg=dec_avg, dec_max=dec_max)
            for dec_min, dec_avg, dec_max in (
                [None if pd.isna(dec) else dec for dec in tuple_row]
                for tuple_row in zip(df_out["MINIMUM"], df_out["AVERAGE"], ser_raw, strict=True)
            )
        ]
        df_out.insert(df_out.columns.get_loc("MAXIMUM"), "MAXIMUM_RAW", ser_raw)
        return df_out
