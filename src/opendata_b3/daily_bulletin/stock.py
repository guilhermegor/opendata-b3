"""BDI stock — the volume of over-the-counter fixed income held in B3's registry (*Estoque*).

Reads B3's ``Stock`` table from the Boletim Diário do Mercado: one row per fixed-income
instrument type (CDB, LCA, CRI, …) for a trading session, with the issued, market and deposited
quantities, the market and deposited volumes in reais, and the number of instruments.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiStockReader

    df = BdiStockReader(date(2026, 12, 4)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.stock import BDI_STOCK
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiStockReader(_BaseBdiReader):
    """Reader for the BDI stock of over-the-counter fixed income (``Stock``).

    Single page by design: a session has one row per instrument type, and the universe is about
    forty codes (43 or 44 rows in every session read between 2026-03-10 and 2026-12-07; 12
    before 2026-03), nowhere near the 1 000-row cap, so the table needs neither
    ``int_max_pages = None`` nor a ``str_sort``. A holiday or weekend returns an empty,
    contract-shaped frame.

    The columns follow B3's glossary *Estoque (Balcão)* (13/08/2026) and live responses, which
    agree on the eight documented fields, their order and their meaning. The source also sends
    a hidden ``DtRef`` that repeats ``RptDt``; it is kept, as the sibling BDI readers do. The
    glossary types dates as ``DD/MM/AAAA`` and numbers as "numérico"; the source sends ISO
    timestamps and JSON numbers, which are typed as dates and numbers.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_field_renames : dict of {str: str}
        The API publishes the glossary's *Instrumento Financeiro* (an instrument **type** code
        such as ``CDB``, not a ticker) under the field code ``TckrSymb``. Kept as is it would
        publish ``TCKR_SYMB``, which a consumer would join against tickers elsewhere in the
        library and silently match nothing.
    list_date_cols : tuple of str
        ``RPT_DT`` and ``DT_REF`` are the reference date of the stock.
    dict_dtypes : dict of {str: str}
        ``INSTRUMENT_TYPE`` is text; ``QUANTITY_INSTRUMENT`` is a count, a nullable ``Int64``
        (the source leaves it null in whole sessions).
    list_decimal_cols : tuple of str
        Volumes carry cents. The three quantities are counts of units, but the source sends
        fractions for some types (CFF, CFA, FDS: ``84307564541.1``), so they are exact
        :class:`decimal.Decimal` too, at the source's own scale. Quantities may be null (CFA
        issued quantity), and volumes are null for CDAWA, which the glossary says has no
        financial value.
    """

    str_source_key = "bdi_stock"
    str_endpoint = "Stock"
    cls_contract = BDI_STOCK
    # Keyed by the API's own field names, applied before the UPPER_SNAKE_CASE conversion.
    dict_field_renames = {"TckrSymb": "InstrumentType"}  # noqa: RUF012 - declarative config
    list_date_cols = ("RPT_DT", "DT_REF")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INSTRUMENT_TYPE": "str",
        "QUANTITY_INSTRUMENT": "Int64",
    }
    list_decimal_cols = (
        "QUANTITY_ISSUED",
        "QUANTITY_MARKET",
        "QUANTITY_DEPOSITED",
        "VOLUME_MARKET",
        "VOLUME_DEPOSITED",
    )
