"""BDI reader of the subscription rights of assets in fungible custody.

Reads B3's ``FugibleCustody`` table from the Boletim Diário do Pregão: the deadlines
to subscribe or assign the rights of assets in fungible custody. ``TCKR_SYMB`` holds
the issuer's name, not a ticker.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSecuritiesFungibleCustodyReader

    df = BdiSecuritiesFungibleCustodyReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``FugibleCustody``
   (``https://arquivos.b3.com.br/bdi/table/FugibleCustody/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.securities_fungible_custody import (
    BDI_SECURITIES_FUNGIBLE_CUSTODY,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiSecuritiesFungibleCustodyReader(_BaseBdiReader):
    """Reader for the BDI ``FugibleCustody`` table, served on one page.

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

    str_source_key = "bdi_securities_fungible_custody"
    str_endpoint = "FugibleCustody"
    cls_contract = BDI_SECURITIES_FUNGIBLE_CUSTODY
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "ISIN_ORIGIN": "str",
        "ISIN_RIGHT": "str",
        "ISIN_SBSCRPTN": "str",
    }
    list_date_cols = (
        "SBSCRPTN_DEADLINE",
        "DEADLINE_ASSGNMNT",
    )
