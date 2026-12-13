"""BDI trade by trade — registered over-the-counter fixed-income trades (*Negócio a negócio*).

Reads B3's ``Trade`` table from the Boletim Diário do Mercado: one row per registered trade, with
the quantity, price, volume, rate, origin, time and situation.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiTradeReader

    df = BdiTradeReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.trade import BDI_TRADE
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiTradeReader(_BaseBdiReader):
    """Reader for the BDI over-the-counter trade by trade (``Trade``).

    Paginated: 32 387 rows over 33 pages of 1 000 on 2026-12-07, so ``int_max_pages`` is
    ``None`` and the read runs until the first empty page. ``str_sort`` is ``TradeCode,IdSer``:
    ``TradeCode`` alone repeats on some rows, so the internal series id breaks the tie and
    keeps a page boundary from repeating or losing a row. No row is removed: B3 adjusts trades
    on the next day (``Situation``), and a repeated ``TradeCode`` is returned as sent.

    The columns follow B3's glossary *Negócio a negócio (Balcão)* (18/03/2026, 14 fields) and
    live responses (2026-12-07). The source adds ``RPT_DT``, a hidden ``DT_REF`` that repeats it,
    and ``ID_SER`` (an integer series id); the glossary names none of them. Further differences
    from the glossary:

    - ``TRADE_TIME`` arrives as ``HH:MM:SS`` text (the source declares ``HH:mm``); the glossary
      says UTC-3. It stays text, as sent;
    - ``ORIGIN`` arrives as ``Pre-registro - Voice`` and ``Registro``; the glossary also lists
      *Negociação - Tela*;
    - ``SITUATION`` arrives as ``Confirmado`` and ``Cancelado``; the glossary also lists
      *Ajustado B3*, *Cancelado B3* and *Cancelado Parcial B3*;
    - ``RATE`` is null on about 63% of rows and ``ISIN`` on about 14%, as the glossary warns.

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
        Sort sent as ``?sort=``.
    list_date_cols : tuple of str
        Report, reference, trade and settlement dates.
    dict_dtypes : dict of {str: str}
        Text columns, and ``ID_SER`` as nullable ``Int64``.
    list_decimal_cols : tuple of str
        Quantity, price, volume and rate, exact :class:`decimal.Decimal` at the source's own
        scale (price and quantity carry up to eight decimals).
    """

    str_source_key = "bdi_trade"
    str_endpoint = "Trade"
    cls_contract = BDI_TRADE
    int_max_pages = None
    str_sort = "TradeCode,IdSer"
    list_date_cols = ("RPT_DT", "DT_REF", "TRADE_DATE", "SETTLEMENT_DT")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INSTRUMENT_TYPE": "str",
        "ISSUER": "str",
        "TCKR_SYMB": "str",
        "ORIGIN": "str",
        "TRADE_TIME": "str",
        "TRADE_CODE": "str",
        "ISIN": "str",
        "SITUATION": "str",
        "ID_SER": "Int64",
    }
    list_decimal_cols = ("QUANTITY", "PRICE", "VOL", "RATE")
