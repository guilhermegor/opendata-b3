"""BDI OTC registration with CCP — o registro diário de derivativos de balcão com CCP.

Reads B3's ``OTCRegistrationCCP`` table from the Boletim Diário do Mercado, on the shared BDI
base, which supplies everything but the declarations below.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiOtcRegistrationCcpReader

    df = BdiOtcRegistrationCcpReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import BDI_OTC_REGISTRATION_CCP
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiOtcRegistrationCcpReader(_BaseBdiReader):
    """Reader for the BDI ``OTCRegistrationCCP`` table (Derivativos de balcão, registro com CCP).

    Single page by design: 3 linhas por pregão, far below the 1 000-row cap, so the table needs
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

    str_source_key = "bdi_otc_registration_ccp"
    str_endpoint = "OTCRegistrationCCP"
    cls_contract = BDI_OTC_REGISTRATION_CCP
    dict_field_renames = {"TckrSymb": "InstrumentType"}  # noqa: RUF012 - declarative config
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INSTRUMENT_TYPE": "str",
        "TRAD_QTY": "Int64",
    }
    list_decimal_cols = ("FINANCIAL_VOL",)
