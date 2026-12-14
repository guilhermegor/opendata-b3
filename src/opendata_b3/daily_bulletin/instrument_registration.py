"""BDI instrument registration — the registration data of over-the-counter fixed income.

Reads B3's ``InstrumentRegistration`` table from the Boletim Diário do Mercado (*Cadastro de
instrumentos*): one row per instrument for a given trading session, with the issuer, the
instrument type, the indexer and spread, the maturity, the issued quantity and unit price, and
how the instrument was offered.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiInstrumentRegistrationReader

    df = BdiInstrumentRegistrationReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.instrument_registration import (
    BDI_INSTRUMENT_REGISTRATION,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiInstrumentRegistrationReader(_BaseBdiReader):
    """Reader for the BDI instrument registration (``InstrumentRegistration``).

    Genuinely paginated, and large: a session spans 271 pages of 1 000 rows on 2026-12-07
    (270 485 rows), then an empty page, so ``int_max_pages`` is ``None``. Every page repeats the
    whole ticker list of the session (about 3.9 MB), so reading one session downloads on the order
    of a gigabyte. B3 does not sort the table by default, so ``str_sort`` asks for ``TckrSymb``,
    which is unique per row (270 485 distinct tickers in 270 485 rows), keeping page boundaries
    stable.

    The 18 columns follow B3's glossary *Cadastro de instrumentos (Balcão)* (version of
    20/08/2025) and live responses, which agree on count, order and meaning. Each row carries one
    more position than the header, always ``null``; the base drops it.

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
        Sort sent as ``?sort=``; the ticker identifies one row.
    list_date_cols : tuple of str
        ``DT_REF`` (trading session) and ``MATURITY``. A far-future maturity such as
        ``2999-01-23`` is a real date, kept as sent.
    dict_dtypes : dict of {str: str}
        ``SERIAL_NUMBER`` is text although the glossary calls it numeric: the source sends
        zero-padded values (``0160``) that a number would turn into ``160``. ``ISSUE_NUMBER`` and
        ``CALCULATION_BASIS`` (252, 360 or 365) are whole numbers, nullable ``Int64``. The
        ``ENCOURAGED`` and ``EFFORT`` flags keep the source's ``True``/``False`` text.
    list_decimal_cols : tuple of str
        The indexer percentage (``102.5``), the spread, the quantity (up to four decimals) and
        the unit price (up to six decimals), kept as exact :class:`decimal.Decimal`. Whole
        numbers arrive where decimals are usual and are kept exact too.
    """

    str_source_key = "bdi_instrument_registration"
    str_endpoint = "InstrumentRegistration"
    cls_contract = BDI_INSTRUMENT_REGISTRATION
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = ("DT_REF", "MATURITY")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "ISIN": "str",
        "ISSUER": "str",
        "INSTRUMENT_TYPE": "str",
        "ENCOURAGED": "str",
        "SERIAL_NUMBER": "str",
        "ISSUE_NUMBER": "Int64",
        "INDEXER": "str",
        "CALCULATION_BASIS": "Int64",
        "EFFORT": "str",
        "ISSUE_TYPE": "str",
        "OFFERT": "str",
    }
    list_decimal_cols = ("INDEXER_PERCENTAGE", "ADDITIONAL_FEE", "QUANTITY_ISSUED", "UNIT_PRICE")
