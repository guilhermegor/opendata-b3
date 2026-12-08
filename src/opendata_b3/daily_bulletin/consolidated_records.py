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

from opendata_b3._internal.config.contracts import BDI_CONSOLIDATED_RECORDS
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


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

    Source irregularities kept as sent, never corrected:

    - ``MAXIMUM`` is about 10^8 times ``CLOSING`` on the sessions read, though the glossary
      defines it as the day's maximum price.
    - ``NUMBER_OF_TRADES`` is ``null`` on every row, and ``OSC`` and ``ISIN`` are the text
      ``"-"`` on every row (the glossary says a missing ISIN is blank).
    - ``QUANTITY`` is ``0`` on most rows, which still carry prices and volume.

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
        nullable ``Int64`` and is entirely null in the source. ``OSC`` stays text because the
        source sends ``"-"``.
    list_decimal_cols : tuple of str
        Quantity, prices and volume, kept as exact :class:`decimal.Decimal` at the source's
        own scale.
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
