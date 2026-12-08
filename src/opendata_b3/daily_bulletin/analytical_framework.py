"""BDI analytical framework of exchange derivatives' open positions (*Quadro analítico*).

One row per market and asset: the open contracts and the reference value in thousands of reais.

Reads B3's ``AnalyticalFramework2`` table from the Boletim Diário do Mercado, on the shared BDI
base, which supplies everything but the declarations below.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiAnalyticalFrameworkReader

    df = BdiAnalyticalFrameworkReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import BDI_ANALYTICAL_FRAMEWORK
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiAnalyticalFrameworkReader(_BaseBdiReader):
    """Reader for the BDI ``AnalyticalFramework2`` table (Quadro analítico das posições em aberto).

    Single page by design: 469 linhas em 07/12/2026, em uma página, far below the 1 000-row
    cap, so the table needs
    neither ``int_max_pages = None`` nor a ``str_sort``. A holiday or weekend returns an empty,
    contract-shaped frame.

    Layout source: see the data contract (checked against the live table metadata captured on
    2026-12-08).

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_field_renames : dict of {str: str}
        Renames the API field whose name would publish the wrong meaning.
    dict_dtypes : dict of {str: str}
        Text and count columns.
    list_decimal_cols : tuple of str
        Money and fractional quantities, exact :class:`decimal.Decimal` (the source mixes
        integer and decimal JSON numbers in one column).
    """

    str_source_key = "bdi_analytical_framework"
    str_endpoint = "AnalyticalFramework2"
    cls_contract = BDI_ANALYTICAL_FRAMEWORK
    dict_field_renames = {"TckrSymb": "Market"}  # noqa: RUF012 - declarative config
    list_date_cols = ("DATE_REF",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "MARKET": "str",
        "ASST": "str",
        "TIPO": "str",
        "OPN_INTRST": "Int64",
    }
    list_decimal_cols = ("REF_VALUE",)
