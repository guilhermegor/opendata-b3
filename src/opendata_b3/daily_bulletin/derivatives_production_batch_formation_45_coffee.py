"""BDI batch formation locations of type 4/5 coffee.

Reads B3's ``DistrionCoffeLocation`` table from the Boletim Diário do Pregão: one row per
location where type 4/5 coffee lots are formed for a given trading session, with the premium
(*ágio*) and discount (*deságio*) counts, the count at the base, the non-standard count, the
total and the share in percent.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferred from the live payload (session 2026-12-09); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesProductionBatchFormation45CoffeeReader

    df = BdiDerivativesProductionBatchFormation45CoffeeReader(date(2026, 12, 9)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Distribuição dos locais de formação de lotes café tipo 4/5"
   (``https://arquivos.b3.com.br/bdi/table/DistrionCoffeLocation/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_production_batch_formation_45_coffee import (  # noqa: E501
    BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_45_COFFEE,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesProductionBatchFormation45CoffeeReader(_BaseBdiReader):
    """Reader for the BDI type 4/5 coffee batch formation locations (``DistrionCoffeLocation``).

    A small table (17 locations on 2026-12-09) served on one page. Asking for a second page does
    not end the read: the endpoint echoes page 1, so ``int_max_pages`` is declared as ``1``. The
    location identifies one row.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table`` (B3's own spelling).
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        ``1``: page 2 repeats page 1, so a second request would duplicate every row.
    dict_dtypes : dict of {str: str}
        ``TCKR_SYMB`` is the location, text; the lot counts are nullable ``Int64``.
        ``BATCH_QUANT`` is null on every sampled row and stays a nullable ``Int64`` column.
    list_date_cols : tuple of str
        Empty: the table carries no date column.
    list_decimal_cols : tuple of str
        ``PERCE``, the share in percent, kept as exact :class:`decimal.Decimal` at the source's
        own text (including the binary-float noise B3 prints, such as ``14.000000000000002``).
    """

    str_source_key = "bdi_derivatives_production_batch_formation_45_coffee"
    str_endpoint = "DistrionCoffeLocation"
    cls_contract = BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_45_COFFEE
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "AGIO": "Int64",
        "BASE": "Int64",
        "DES_AGIO": "Int64",
        "NON_STANDARD": "Int64",
        "TOTAL": "Int64",
        "BATCH_QUANT": "Int64",
    }
    list_date_cols = ()
    list_decimal_cols = ("PERCE",)
