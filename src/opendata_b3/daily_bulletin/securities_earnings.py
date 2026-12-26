"""BDI reader of the earnings credited on securities.

Reads B3's ``ProventionCreditVariable`` table from the Boletim Diário do Pregão: the
earnings credited in the session. ``TCKR_SYMB`` holds the issuer's name, not a
ticker. Rows have no identifier of their own.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document that defines these columns.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSecuritiesEarningsReader

    df = BdiSecuritiesEarningsReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``ProventionCreditVariable``
   (``https://arquivos.b3.com.br/bdi/table/ProventionCreditVariable/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.securities_earnings import (
    BDI_SECURITIES_EARNINGS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiSecuritiesEarningsReader(_BaseBdiReader):
    """Reader for the BDI ``ProventionCreditVariable`` table, served on one page.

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

    str_source_key = "bdi_securities_earnings"
    str_endpoint = "ProventionCreditVariable"
    cls_contract = BDI_SECURITIES_EARNINGS
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "CODE": "str",
        "EARNINGS_TYPE": "str",
    }
    list_date_cols = (
        "DATE_AGE",
        "CREDIT_DATE",
    )
    list_decimal_cols = ("VALUE",)
