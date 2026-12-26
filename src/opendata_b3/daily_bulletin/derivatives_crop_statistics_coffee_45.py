"""BDI crop statistics of approved certified coffee lots — Arabica 4/5.

Reads B3's ``HarvestCoffeApprov`` table from the Boletim Diário do Pregão: one row per crop
(*safra*) for a given trading session, with the lot total, the premium (*ágio*) and discount
(*deságio*) counts, the standard-lot base and the share in percent.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferred from the live payload (session 2026-12-09); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesCropStatisticsCoffee45Reader

    df = BdiDerivativesCropStatisticsCoffee45Reader(date(2026, 12, 9)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Estatísticas de safras dos lotes de cafés certificados -
   aprovados - café Arábica 4/5"
   (``https://arquivos.b3.com.br/bdi/table/HarvestCoffeApprov/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_crop_statistics_coffee_45 import (  # noqa: E501
    BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesCropStatisticsCoffee45Reader(_BaseBdiReader):
    """Reader for the BDI approved certified coffee lots crop statistics (``HarvestCoffeApprov``).

    A tiny table (two crops on 2026-12-09) served on one page. Asking for a second page does not
    end the read: the endpoint echoes page 1, so ``int_max_pages`` stays at ``1``. The crop
    identifies one row.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table`` (B3's own spelling).
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_dtypes : dict of {str: str}
        ``TCKR_SYMB`` is the crop (``2025/2026``), text; the lot counts are nullable ``Int64``.
    list_date_cols : tuple of str
        Empty: the table carries no date column.
    list_decimal_cols : tuple of str
        ``PERCE``, the share in percent, kept as exact :class:`decimal.Decimal` at the source's
        own scale.
    """

    str_source_key = "bdi_derivatives_crop_statistics_coffee_45"
    str_endpoint = "HarvestCoffeApprov"
    cls_contract = BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45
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
