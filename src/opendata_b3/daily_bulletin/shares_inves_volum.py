"""BDI investor participation.

Reads B3's ``SharesInvesVolum`` table from the Boletim Diário do Pregão.

Layout inferido do payload ao vivo (layout inferred from the live payload, 19 sessions from
2026-11-27 to 2026-12-23); B3 publishes no document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSharesInvesVolumReader

    df = BdiSharesInvesVolumReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Participação dos investidores"
   (``https://arquivos.b3.com.br/bdi/table/SharesInvesVolum/<start>/<end>/<page>/<pageSize>``).

``_RE_REFERENCE``: The date the accumulated figures run up to, as the table's text states it.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re

import pandas as pd

from opendata_b3._internal.config.contracts.daily_bulletin.shares_inves_volum import (  # noqa: E501
    BDI_SHARES_INVES_VOLUM,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader, _read_table_text


_RE_REFERENCE = re.compile(r"até o dia (\d{2})/(\d{2})/(\d{4})")


@type_checker
def _parse_reference_date(str_text: str) -> date:
    """Return the reference date a table text states.

    Parameters
    ----------
    str_text : str
        The table's texts.

    Returns
    -------
    datetime.date
        The date.

    Raises
    ------
    ValueError
        If the text states none.
    """
    cls_match = _RE_REFERENCE.search(str_text)
    if cls_match is None:
        raise ValueError(f"no reference date in the table text: {str_text!r}")
    str_day, str_month, str_year = cls_match.groups()
    return date(int(str_year), int(str_month), int(str_day))


class BdiSharesInvesVolumReader(_BaseBdiReader):
    """Reader for the BDI table ``SharesInvesVolum``, served on one page.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page.
    dict_field_renames : dict of {str: str}
        Names taken from B3's column labels.
    list_date_cols : tuple of str
        The reference date.
    dict_dtypes : dict of {str: str}
        The investor type, as text.
    list_decimal_cols : tuple of str
        Volumes (BRL thousands) and shares (%).
    """

    str_source_key = "bdi_shares_inves_volum"
    str_endpoint = "SharesInvesVolum"
    cls_contract = BDI_SHARES_INVES_VOLUM
    int_max_pages = 1
    dict_field_renames = {  # noqa: RUF012 - declarative class-level config
        "TckrSymb": "InvestorType",
        "Purchase": "PurchaseVlm",
        "Sales": "PurchaseParticipation",
        "Partmil": "SalesVlm",
        "PartPer": "SalesParticipation",
    }
    list_date_cols = ("REFERENCE_DATE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INVESTOR_TYPE": "str",
    }
    list_decimal_cols = (
        "PURCHASE_VLM",
        "PURCHASE_PARTICIPATION",
        "SALES_VLM",
        "SALES_PARTICIPATION",
    )

    def _frame_from_payload(self, path_page: Path) -> pd.DataFrame:
        """Build the page's frame and add ``REFERENCE_DATE``, read from the table's text.

        Parameters
        ----------
        path_page : pathlib.Path
            The downloaded JSON page.

        Returns
        -------
        pandas.DataFrame
            The page's rows with ``REFERENCE_DATE``, or an empty frame when there is no data.

        Raises
        ------
        ValueError
            When the table's text does not state the reference date in the expected shape.
        """
        df_page = super()._frame_from_payload(path_page)
        if df_page.empty:
            return df_page
        df_page["REFERENCE_DATE"] = _parse_reference_date(_read_table_text(path_page))
        return df_page
