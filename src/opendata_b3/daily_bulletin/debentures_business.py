"""BDI debentures business — fixed-income securities traded on Puma.

Reads B3's ``DebenturesBusiness`` table from the Boletim Diário do Mercado (*Negócios de VM de
renda fixa realizados no Puma*): per instrument, the session's opening, minimum, maximum, average
and final prices, the closing reference price, the offers, the quantity, the number of trades and
the volume.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDebenturesBusinessReader

    df = BdiDebenturesBusinessReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.debentures_business import (
    BDI_DEBENTURES_BUSINESS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDebenturesBusinessReader(_BaseBdiReader):
    """Reader for the BDI securities traded on Puma (``DebenturesBusiness``).

    Single page by design: 80 rows on 2026-12-07, one per instrument traded. A holiday or
    weekend returns an empty, contract-shaped frame. The source keeps 18 months of history
    (``limitDate`` ``M-18``), not the 21 days of most tables.

    The 14 columns follow B3's glossary *Negócios de VM de renda fixa realizados no Puma -
    Balcão* (17/03/2026) and live responses (2026-12-07): the same fields, in the same order,
    with the same names.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_date_cols : tuple of str
        The session date.
    dict_dtypes : dict of {str: str}
        The instrument code and company name are text; ``QUANT`` (quantity) and ``NEG``
        (number of trades) are counts, nullable ``Int64``.
    list_decimal_cols : tuple of str
        The prices, offers and volume in reais, exact :class:`decimal.Decimal` at the source's
        own scale.
    """

    str_source_key = "bdi_debentures_business"
    str_endpoint = "DebenturesBusiness"
    cls_contract = BDI_DEBENTURES_BUSINESS
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "TCKR_SYMB": "str",
        "COMPANY": "str",
        "QUANT": "Int64",
        "NEG": "Int64",
    }
    list_decimal_cols = (
        "OPENING",
        "MINIMUM",
        "MAXIMUM",
        "AVERAGE",
        "FINAL",
        "CLOS_REF_PRIC",
        "PURCHASE_OFFER",
        "SALE_OFFER",
        "VOLUME",
    )
