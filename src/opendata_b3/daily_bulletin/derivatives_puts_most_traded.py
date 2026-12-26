"""BDI most traded put options — the *opções de venda* with the largest volume in the session.

Reads B3's ``OptionsSelling`` table from the Boletim Diário do Pregão: one row per option series
for a given trading session, with its expiry, strike price, the volume traded and its share of
the total.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, session
2026-12-10); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesPutsMostTradedReader

    df = BdiDerivativesPutsMostTradedReader(date(2026, 12, 10)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Opções de venda mais negociadas"
   (``https://arquivos.b3.com.br/bdi/table/OptionsSelling/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_puts_most_traded import (
    BDI_DERIVATIVES_PUTS_MOST_TRADED,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesPutsMostTradedReader(_BaseBdiReader):
    """Reader for the BDI most traded put options (``OptionsSelling``).

    A short ranking (five rows on 2026-12-10) served on one page. Asking for a second page does
    not end the read: the endpoint echoes page 1, so ``int_max_pages`` stays at ``1``. The
    ticker identifies one row.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table`` (B3's own spelling).
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page: the endpoint echoes page 1 for any page number.
    list_date_cols : tuple of str
        ``DUE_DATE``, the option expiry; the source sends it as a timestamp, ``T20:59:59``.
    dict_dtypes : dict of {str: str}
        ``TCKR_SYMB`` is the option ticker, text.
    list_decimal_cols : tuple of str
        The strike price, the volume in BRL thousand and the share in percent, kept as exact
        :class:`decimal.Decimal` at the source's own scale (the share arrives with 15 digits).
    """

    str_source_key = "bdi_derivatives_puts_most_traded"
    str_endpoint = "OptionsSelling"
    cls_contract = BDI_DERIVATIVES_PUTS_MOST_TRADED
    int_max_pages = 1
    list_date_cols = ("DUE_DATE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
    }
    list_decimal_cols = ("EXER_PRIC", "VLM_TRADED_DAY", "PART")
