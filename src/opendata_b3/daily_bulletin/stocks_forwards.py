"""BDI reader of the stock forward market.

Reads B3's ``ForwardMarket`` table from the Boletim Diário do Pregão: the session's
stock forward trades, one row per asset and term. ``COD`` holds the share
specification, although B3 labels it "Código IF".

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiStocksForwardsReader

    df = BdiStocksForwardsReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``ForwardMarket``
   (``https://arquivos.b3.com.br/bdi/table/ForwardMarket/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_forwards import (
    BDI_STOCKS_FORWARDS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiStocksForwardsReader(_BaseBdiReader):
    """Reader for the BDI ``ForwardMarket`` table, served on one page.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_dtypes : dict of {str: str}
        Text and integer columns; dates and decimals are listed apart.
    """

    str_source_key = "bdi_stocks_forwards"
    str_endpoint = "ForwardMarket"
    cls_contract = BDI_STOCKS_FORWARDS
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "COMPANY": "str",
        "COD": "str",
        "TERM": "Int64",
        "NUM": "Int64",
        "TRAD_QTY": "Int64",
    }
    list_decimal_cols = (
        "OPENING",
        "MINIMUM",
        "MAXIMUM",
        "AVERAGE",
        "CLOSING",
        "OSCILLATION",
        "PCH_PRIC",
        "SL_PRIC",
        "OFFERS",
        "TRADES",
    )
