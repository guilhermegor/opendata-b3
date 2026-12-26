"""BDI equities greatest downsides — the day's largest losses in the cash market.

Reads B3's ``InCashMarketBiggestLow`` table from the Boletim Diário do Pregão: one row per
instrument among the session's largest losses, with its specification code, its price in BRL and
its oscillation in percent.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, session
2026-12-10); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiEquitiesGreatestDownsidesReader

    df = BdiEquitiesGreatestDownsidesReader(date(2026, 12, 10)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Mercado à vista - maiores baixas"
   (``https://arquivos.b3.com.br/bdi/table/InCashMarketBiggestLow/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.equities_greatest_downsides import (
    BDI_EQUITIES_GREATEST_DOWNSIDES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiEquitiesGreatestDownsidesReader(_BaseBdiReader):
    """Reader for the BDI cash-market greatest downsides (``InCashMarketBiggestLow``).

    A ten-row table served on one page (``pageCount`` is 1). Asking for a second page does not
    end the read: the endpoint echoes page 1, so ``int_max_pages`` stays at ``1``.
    ``TCKR_SYMB`` is the unique row key.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page: the endpoint echoes page 1 for any page number.
    dict_dtypes : dict of {str: str}
        The ticker and the specification code, as text.
    list_decimal_cols : tuple of str
        The price in BRL and the oscillation in percent, kept as exact
        :class:`decimal.Decimal` from the source's own text.
    """

    str_source_key = "bdi_equities_greatest_downsides"
    str_endpoint = "InCashMarketBiggestLow"
    cls_contract = BDI_EQUITIES_GREATEST_DOWNSIDES
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "COD": "str",
    }
    list_decimal_cols = ("PRICE", "OSCILLATION_DESC")
