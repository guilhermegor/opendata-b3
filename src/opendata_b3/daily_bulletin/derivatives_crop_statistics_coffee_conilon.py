"""BDI crop statistics of approved certified coffee lots — Conilon.

Reads B3's ``CNLHarvestCoffeApprov`` table from the Boletim Diário do Pregão: one row per crop
(*safra*) for a given trading session, with the lot total, the lot counts by
class (two premium classes, base and non-standard) and the share in percent.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (session 2026-12-09); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesCropStatisticsCoffeeConilonReader

    df = BdiDerivativesCropStatisticsCoffeeConilonReader(date(2026, 12, 9)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Estatísticas de safras dos lotes de cafés certificados -
   aprovados - café Conilon"
   (``https://arquivos.b3.com.br/bdi/table/CNLHarvestCoffeApprov/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_crop_statistics_coffee_conilon import (  # noqa: E501
    BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesCropStatisticsCoffeeConilonReader(_BaseBdiReader):
    """Reader for the BDI approved certified Conilon coffee lots crop statistics.

    Endpoint ``CNLHarvestCoffeApprov``. A tiny table (one crop on 2026-12-09) served on one
    page; the second page is empty, so ``int_max_pages`` is declared ``1`` rather than relying
    on the base default. The crop identifies one row.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        ``1``: the table fits one page.
    dict_dtypes : dict of {str: str}
        ``TCKR_SYMB`` is the crop (``2026/2027``), text; the lot counts are nullable ``Int64``.
    list_date_cols : tuple of str
        Empty: the table carries no date column.
    list_decimal_cols : tuple of str
        ``PERCE``, the share in percent, kept as exact :class:`decimal.Decimal` at the source's
        own scale.

    Notes
    -----
    B3's labels are shifted against its field names: ``AGIO`` is labelled "Ágio++", ``BASE``
    "Agio+" and ``DES_AGIO`` "Base". The columns keep the field names, so ``DES_AGIO`` is not a
    discount.
    """

    str_source_key = "bdi_derivatives_crop_statistics_coffee_conilon"
    str_endpoint = "CNLHarvestCoffeApprov"
    cls_contract = BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "TOTA": "Int64",
        "AGIO": "Int64",
        "BASE": "Int64",
        "DES_AGIO": "Int64",
        "NON_STANDARD": "Int64",
        "TOTAL": "Int64",
    }
    list_date_cols = ()
    list_decimal_cols = ("PERCE",)
