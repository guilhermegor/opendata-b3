"""BDI reader of the deadlines to deposit securities.

Reads B3's ``DeadlineDepositSecurities`` table from the Boletim Diário do Pregão: the
deadlines to deposit securities in custody and keep the right to the event.
``TCKR_SYMB`` holds a company or fund name, not a ticker.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document that defines these columns.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSecuritiesDeadlineDepositiesReader

    df = BdiSecuritiesDeadlineDepositiesReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``DeadlineDepositSecurities``
   (``https://arquivos.b3.com.br/bdi/table/DeadlineDepositSecurities/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.securities_deadline_deposities import (
    BDI_SECURITIES_DEADLINE_DEPOSITIES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiSecuritiesDeadlineDepositiesReader(_BaseBdiReader):
    """Reader for the BDI ``DeadlineDepositSecurities`` table, served on one page.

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

    str_source_key = "bdi_securities_deadline_deposities"
    str_endpoint = "DeadlineDepositSecurities"
    cls_contract = BDI_SECURITIES_DEADLINE_DEPOSITIES
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "CODE": "str",
        "EARNINGS": "str",
    }
    list_date_cols = ("UPDATE_DATE",)
